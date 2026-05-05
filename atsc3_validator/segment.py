"""ISO BMFF init segment fetcher and binary parser.

Fetches init and media segments over HTTP, parses ISO BMFF box structure,
and extracts codec configuration records (hvcC) and timing info (tfdt).
"""

import struct
from typing import Any, Dict, List, Optional, Tuple
import httpx

from atsc3_validator.parser import MPDParser


# ---------------------------------------------------------------------------
# HTTP segment fetcher
# ---------------------------------------------------------------------------

async def fetch_segment(url: str, timeout: float = 15.0) -> bytes:
    """Fetch a single segment by URL."""
    async with httpx.AsyncClient(timeout=timeout) as client:
        resp = await client.get(url)
        resp.raise_for_status()
        return resp.content


def fetch_segment_sync(url: str, timeout: float = 15.0) -> bytes:
    """Fetch a single segment by URL (synchronous)."""
    with httpx.Client(timeout=timeout) as client:
        resp = client.get(url)
        resp.raise_for_status()
        return resp.content


def resolve_segment_urls(mpd: MPDParser) -> Dict[str, Any]:
    """Extract init and media segment URLs from the MPD.

    Returns a dict like:
    {
        "video": {"init": "http://.../init.mp4", "media_template": "...", ...},
        "audio": {"init": "http://.../audio_init.mp4", ...},
        ...
    }
    """
    base = mpd.base_url or ""
    ns = "urn:mpeg:dash:schema:mpd:2011"
    result = {}

    for adapt in mpd.root.iter(f"{{{ns}}}AdaptationSet"):
        content_type = adapt.get("contentType", "unknown")
        seg_tpl = adapt.find(f"{{{ns}}}SegmentTemplate")
        if seg_tpl is None:
            continue

        init_path = seg_tpl.get("initialization", "")
        media_tpl = seg_tpl.get("media", "")
        timescale = int(seg_tpl.get("timescale", "1"))
        duration = int(seg_tpl.get("duration", "0"))
        start_number = int(seg_tpl.get("startNumber", "1"))

        result[content_type] = {
            "init_url": base + init_path,
            "media_template": base + media_tpl,
            "timescale": timescale,
            "duration": duration,
            "start_number": start_number,
        }

    return result


# ---------------------------------------------------------------------------
# ISO BMFF box parser
# ---------------------------------------------------------------------------

class Box:
    """A parsed ISO BMFF box."""

    def __init__(
        self,
        box_type: str,
        offset: int,
        size: int,
        data: bytes,
        children: Optional[List["Box"]] = None,
    ):
        self.box_type = box_type
        self.offset = offset
        self.size = size
        self.data = data
        self.children = children or []

    def find(self, box_type: str) -> Optional["Box"]:
        """Find the first child box of the given type (recursive)."""
        for child in self.children:
            if child.box_type == box_type:
                return child
            found = child.find(box_type)
            if found:
                return found
        return None

    def find_all(self, box_type: str) -> List["Box"]:
        """Find all descendant boxes of the given type."""
        result = []
        for child in self.children:
            if child.box_type == box_type:
                result.append(child)
            result.extend(child.find_all(box_type))
        return result

    def __repr__(self) -> str:
        return f"Box({self.box_type!r}, size={self.size}, children={len(self.children)})"


# Container box types that hold child boxes
CONTAINER_TYPES = {
    "moov", "trak", "mdia", "minf", "stbl", "dinf",
    "mvex", "moof", "traf", "edts", "sinf", "schi",
    "udta", "meta",
}


def parse_boxes(data: bytes, offset: int = 0) -> List[Box]:
    """Parse top-level ISO BMFF boxes from raw bytes."""
    boxes = []
    pos = offset
    while pos < len(data):
        if pos + 8 > len(data):
            break
        size = struct.unpack(">I", data[pos:pos + 4])[0]
        box_type = data[pos + 4:pos + 8].decode("ascii", errors="replace")

        if size == 1:
            # 64-bit extended size
            if pos + 16 > len(data):
                break
            size = struct.unpack(">Q", data[pos + 8:pos + 16])[0]
            header_size = 16
        elif size == 0:
            # Box extends to end of data
            size = len(data) - pos
            header_size = 8
        else:
            header_size = 8

        if size < header_size:
            break

        box_data = data[pos + header_size:pos + size]
        children = []
        if box_type in CONTAINER_TYPES:
            children = parse_boxes(data, pos + header_size)

        boxes.append(Box(
            box_type=box_type,
            offset=pos,
            size=size,
            data=box_data,
            children=children,
        ))
        pos += size

    return boxes


def parse_segment(data: bytes) -> List[Box]:
    """Parse an ISO BMFF segment (init or media) into a box tree."""
    return parse_boxes(data)


# ---------------------------------------------------------------------------
# Specialized parsers for specific box types
# ---------------------------------------------------------------------------

def parse_stsd_for_hvcc(boxes: List[Box]) -> Optional[Dict[str, Any]]:
    """Navigate moov > trak > mdia > minf > stbl > stsd to find hvcC.

    Returns a dict with hvcC fields, or None if not found.
    """
    for box in boxes:
        stsd = box.find("stsd")
        if stsd is None:
            continue
        # stsd has a 8-byte header (version + entry_count) then sample entries
        if len(stsd.data) < 8:
            continue
        # Parse the sample entry inside stsd
        inner = stsd.data[8:]  # skip version(4) + entry_count(4)
        return _find_hvcc_in_sample_entry(inner)
    return None


def _find_hvcc_in_sample_entry(data: bytes) -> Optional[Dict[str, Any]]:
    """Find and parse hvcC box within a sample entry (hev1/hvc1)."""
    # Sample entry: size(4) + type(4) + reserved(6) + data_ref_idx(2) + ...
    if len(data) < 8:
        return None
    entry_type = data[4:8].decode("ascii", errors="replace")

    # Skip the sample entry header: 8 (size+type) + 6 (reserved) + 2 (data_ref_idx)
    # For visual sample entries: + 2(pre_defined) + 2(reserved) + 12(pre_defined)
    # + 2(width) + 2(height) + 4(horiz_res) + 4(vert_res) + 4(reserved)
    # + 2(frame_count) + 32(compressor_name) + 2(depth) + 2(pre_defined)
    # Total visual sample entry header = 78 bytes
    visual_header_size = 78
    if len(data) < visual_header_size + 8:
        return None

    # Extract width/height from the visual sample entry
    width = struct.unpack(">H", data[32:34])[0]
    height = struct.unpack(">H", data[34:36])[0]

    # Parse sub-boxes within the sample entry
    inner_boxes = parse_boxes(data, visual_header_size)
    for b in inner_boxes:
        if b.box_type == "hvcC":
            return _parse_hvcc(b.data, entry_type, width, height)
    return None


def _parse_hvcc(data: bytes, sample_entry_type: str = "",
                width: int = 0, height: int = 0) -> Optional[Dict[str, Any]]:
    """Parse HEVCDecoderConfigurationRecord from hvcC box data."""
    if len(data) < 23:
        return None

    config_version = data[0]
    byte1 = data[1]
    general_profile_space = (byte1 >> 6) & 0x03
    general_tier_flag = (byte1 >> 5) & 0x01
    general_profile_idc = byte1 & 0x1F

    general_profile_compat = struct.unpack(">I", data[2:6])[0]

    # bytes 6-11: general_constraint_indicator_flags (48 bits)
    general_level_idc = data[12]

    # bytes 13-14: min_spatial_segmentation_idc (12 bits)
    # byte 15: parallelismType (2 bits)
    chroma_format_idc = data[16] & 0x03
    bit_depth_luma = (data[17] & 0x07) + 8
    bit_depth_chroma = (data[18] & 0x07) + 8

    # bytes 19-20: avgFrameRate
    # byte 21: constantFrameRate(2), numTemporalLayers(3),
    #   temporalIdNested(1), lengthSizeMinusOne(2)
    byte21 = data[21]
    length_size_minus_one = byte21 & 0x03
    num_temporal_layers = (byte21 >> 2) & 0x07

    num_arrays = data[22]

    # Count NALU arrays and look for VPS/SPS/PPS
    nalu_types = set()
    pos = 23
    for _ in range(num_arrays):
        if pos + 3 > len(data):
            break
        array_type = data[pos] & 0x3F
        nalu_types.add(array_type)
        num_nalus = struct.unpack(">H", data[pos + 1:pos + 3])[0]
        pos += 3
        for _ in range(num_nalus):
            if pos + 2 > len(data):
                break
            nalu_len = struct.unpack(">H", data[pos:pos + 2])[0]
            pos += 2 + nalu_len

    return {
        "config_version": config_version,
        "general_profile_space": general_profile_space,
        "general_tier_flag": general_tier_flag,
        "general_profile_idc": general_profile_idc,
        "general_profile_compat": general_profile_compat,
        "general_level_idc": general_level_idc,
        "chroma_format_idc": chroma_format_idc,
        "bit_depth_luma": bit_depth_luma,
        "bit_depth_chroma": bit_depth_chroma,
        "length_size_minus_one": length_size_minus_one,
        "num_temporal_layers": num_temporal_layers,
        "num_arrays": num_arrays,
        "has_vps": 32 in nalu_types,  # NAL type 32 = VPS
        "has_sps": 33 in nalu_types,  # NAL type 33 = SPS
        "has_pps": 34 in nalu_types,  # NAL type 34 = PPS
        "nalu_array_count": len(nalu_types),
        "sample_entry_type": sample_entry_type,
        "width": width,
        "height": height,
        "raw_size": len(data),
    }


def parse_tkhd(boxes: List[Box]) -> Optional[Dict[str, Any]]:
    """Extract width/height from tkhd box."""
    for box in boxes:
        tkhd = box.find("tkhd")
        if tkhd is None:
            continue
        data = tkhd.data
        if len(data) < 4:
            continue
        version = data[0]
        if version == 0:
            # width @ offset 76, height @ offset 80 (as 16.16 fixed point)
            if len(data) < 84:
                continue
            w = struct.unpack(">I", data[76:80])[0] >> 16
            h = struct.unpack(">I", data[80:84])[0] >> 16
        else:
            # version 1: width @ offset 88, height @ offset 92
            if len(data) < 96:
                continue
            w = struct.unpack(">I", data[88:92])[0] >> 16
            h = struct.unpack(">I", data[92:96])[0] >> 16
        return {"width": w, "height": h}
    return None


def parse_mdhd(boxes: List[Box]) -> Optional[Dict[str, Any]]:
    """Extract timescale from mdhd box."""
    for box in boxes:
        mdhd = box.find("mdhd")
        if mdhd is None:
            continue
        data = mdhd.data
        if len(data) < 4:
            continue
        version = data[0]
        if version == 0:
            if len(data) < 20:
                continue
            timescale = struct.unpack(">I", data[12:16])[0]
        else:
            if len(data) < 28:
                continue
            timescale = struct.unpack(">I", data[20:24])[0]
        return {"timescale": timescale}
    return None


def parse_hdlr(boxes: List[Box]) -> Optional[str]:
    """Extract handler type from hdlr box."""
    for box in boxes:
        hdlr = box.find("hdlr")
        if hdlr is None:
            continue
        data = hdlr.data
        # version(1) + flags(3) + pre_defined(4) + handler_type(4)
        if len(data) < 12:
            continue
        handler = data[8:12].decode("ascii", errors="replace")
        return handler
    return None


def parse_tfdt(box_data: bytes) -> Optional[int]:
    """Parse tfdt box data to get baseMediaDecodeTime."""
    if len(box_data) < 4:
        return None
    version = box_data[0]
    if version == 0:
        if len(box_data) < 8:
            return None
        return struct.unpack(">I", box_data[4:8])[0]
    else:
        if len(box_data) < 12:
            return None
        return struct.unpack(">Q", box_data[4:12])[0]


def parse_elst(boxes: List[Box]) -> bool:
    """Check if an edit list (elst) box is present."""
    for box in boxes:
        if box.find("elst") is not None:
            return True
    return False


# ---------------------------------------------------------------------------
# High-level: fetch and parse all segments for an MPD
# ---------------------------------------------------------------------------

def fetch_and_parse_init(
    mpd: MPDParser,
    content_type: str = "video",
) -> Tuple[Optional[bytes], Optional[List[Box]]]:
    """Fetch and parse the init segment for the given content type.

    Returns (raw_bytes, parsed_boxes) or (None, None) on failure.
    """
    urls = resolve_segment_urls(mpd)
    info = urls.get(content_type)
    if not info:
        return None, None

    try:
        raw = fetch_segment_sync(info["init_url"])
        boxes = parse_segment(raw)
        return raw, boxes
    except Exception:
        return None, None


def fetch_media_segments(
    mpd: MPDParser,
    content_type: str = "video",
    count: int = 3,
) -> List[Tuple[int, Optional[bytes], Optional[List[Box]]]]:
    """Fetch consecutive media segments.

    Returns a list of (segment_number, raw_bytes, parsed_boxes).
    Missing segments return (num, None, None).
    """
    urls = resolve_segment_urls(mpd)
    info = urls.get(content_type)
    if not info:
        return []

    results = []
    template = info["media_template"]
    start = info["start_number"]

    for i in range(count):
        num = start + i
        url = template.replace("$Number$", str(num))
        try:
            raw = fetch_segment_sync(url)
            boxes = parse_segment(raw)
            results.append((num, raw, boxes))
        except httpx.HTTPStatusError:
            results.append((num, None, None))
        except Exception:
            results.append((num, None, None))

    return results
