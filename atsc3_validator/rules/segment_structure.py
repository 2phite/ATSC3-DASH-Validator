"""Segment Structure rules — init + media segment box checks."""

from atsc3_validator.models import RuleStatus, ValidationResult
from atsc3_validator.rules.base import register_rule

CAT = "Segment Structure"


def _boxes(init_data):
    if init_data and isinstance(init_data, dict):
        return init_data.get("boxes")
    return None


def _segments(segments):
    if segments and isinstance(segments, dict):
        return segments.get("media_segments", [])
    return []


def _skip(rule_id, name, ref):
    return ValidationResult(
        id=rule_id, name=name,
        status=RuleStatus.WARN, reference=ref,
        detail="Segment data not available",
    )


@register_rule(
    id="SEG-INIT-001",
    name="Init segment contains ftyp box",
    category=CAT,
    reference="ISO 14496-12: Init segment should contain ftyp box",
)
def check_ftyp(mpd, segments=None, init_data=None):
    ref = "ISO 14496-12: Init segment should contain ftyp box"
    boxes = _boxes(init_data)
    if not boxes:
        return _skip("SEG-INIT-001", "Init segment contains ftyp box", ref)
    ok = any(b.box_type == "ftyp" for b in boxes)
    return ValidationResult(
        id="SEG-INIT-001",
        name="Init segment contains ftyp box",
        status=RuleStatus.PASS if ok else RuleStatus.FAIL,
        reference=ref,
    )


@register_rule(
    id="SEG-INIT-002",
    name="Init segment contains moov box",
    category=CAT,
    reference="ISO 14496-12: Init segment shall contain moov box",
)
def check_moov(mpd, segments=None, init_data=None):
    ref = "ISO 14496-12: Init segment shall contain moov box"
    boxes = _boxes(init_data)
    if not boxes:
        return _skip("SEG-INIT-002", "Init segment contains moov box", ref)
    ok = any(b.box_type == "moov" for b in boxes)
    return ValidationResult(
        id="SEG-INIT-002",
        name="Init segment contains moov box",
        status=RuleStatus.PASS if ok else RuleStatus.FAIL,
        reference=ref,
    )


@register_rule(
    id="SEG-INIT-004",
    name="HEVCDecoderConfigurationRecord (hvcC) present",
    category=CAT,
    reference="ISO 14496-15: hvcC box shall be present for HEVC",
)
def check_hvcc_present(mpd, segments=None, init_data=None):
    ref = "ISO 14496-15: hvcC box shall be present for HEVC"
    if not init_data or not isinstance(init_data, dict):
        return _skip(
            "SEG-INIT-004",
            "HEVCDecoderConfigurationRecord (hvcC) present", ref,
        )
    ok = init_data.get("hvcc") is not None
    return ValidationResult(
        id="SEG-INIT-004",
        name="HEVCDecoderConfigurationRecord (hvcC) present",
        status=RuleStatus.PASS if ok else RuleStatus.FAIL,
        reference=ref,
    )


@register_rule(
    id="SEG-INIT-005",
    name="Init segment size",
    category=CAT,
    reference="Init segment byte size",
)
def check_init_size(mpd, segments=None, init_data=None):
    ref = "Init segment byte size"
    if not init_data or not isinstance(init_data, dict):
        return _skip("SEG-INIT-005", "Init segment size", ref)
    size = init_data.get("raw_size", 0)
    return ValidationResult(
        id="SEG-INIT-005",
        name="Init segment size",
        status=RuleStatus.PASS,
        value=f"{size} bytes",
        reference=ref,
    )


def _media_seg_rule(seg_idx, check_type, segments):
    """Helper to create media segment check results."""
    segs = _segments(segments)
    if seg_idx >= len(segs):
        return None
    num, raw, boxes = segs[seg_idx]
    if raw is None:
        if check_type == "availability":
            return ValidationResult(
                id=f"SEG-MEDIA-{seg_idx + 1:03d}",
                name=f"Segment {seg_idx} (num={num}) not available",
                status=RuleStatus.PASS,
                value="HTTP 404",
                reference="",
            )
        return None
    return num, raw, boxes


@register_rule(
    id="SEG-MEDIA-001-MOOF",
    name="Segment 0 contains moof",
    category=CAT,
    reference="ISO 14496-12: Media segment shall contain moof box",
)
def check_seg0_moof(mpd, segments=None, init_data=None):
    ref = "ISO 14496-12: Media segment shall contain moof box"
    segs = _segments(segments)
    if not segs:
        return _skip("SEG-MEDIA-001-MOOF", "Segment 0 contains moof", ref)
    num, raw, boxes = segs[0]
    if raw is None or boxes is None:
        return _skip("SEG-MEDIA-001-MOOF", "Segment 0 contains moof", ref)
    ok = any(b.box_type == "moof" for b in boxes)
    return ValidationResult(
        id="SEG-MEDIA-001-MOOF",
        name="Segment 0 contains moof",
        status=RuleStatus.PASS if ok else RuleStatus.FAIL,
        reference=ref,
    )


@register_rule(
    id="SEG-MEDIA-001-TFDT",
    name="Segment 0 contains tfdt",
    category=CAT,
    reference="ISO 14496-12: Media segment should contain tfdt",
)
def check_seg0_tfdt(mpd, segments=None, init_data=None):
    ref = "ISO 14496-12: Media segment should contain tfdt"
    segs = _segments(segments)
    if not segs:
        return _skip("SEG-MEDIA-001-TFDT", "Segment 0 contains tfdt", ref)
    num, raw, boxes = segs[0]
    if raw is None or boxes is None:
        return _skip("SEG-MEDIA-001-TFDT", "Segment 0 contains tfdt", ref)
    found = False
    for b in boxes:
        if b.find("tfdt"):
            found = True
            break
    return ValidationResult(
        id="SEG-MEDIA-001-TFDT",
        name="Segment 0 contains tfdt",
        status=RuleStatus.PASS if found else RuleStatus.FAIL,
        reference=ref,
    )


@register_rule(
    id="SEG-MEDIA-001-SIZE",
    name="Segment 0 size",
    category=CAT,
    reference="Media segment byte size",
)
def check_seg0_size(mpd, segments=None, init_data=None):
    ref = "Media segment byte size"
    segs = _segments(segments)
    if not segs:
        return _skip("SEG-MEDIA-001-SIZE", "Segment 0 size", ref)
    num, raw, boxes = segs[0]
    if raw is None:
        return _skip("SEG-MEDIA-001-SIZE", "Segment 0 size", ref)
    return ValidationResult(
        id="SEG-MEDIA-001-SIZE",
        name="Segment 0 size",
        status=RuleStatus.PASS,
        value=f"{len(raw)} bytes",
        reference=ref,
    )


@register_rule(
    id="SEG-MEDIA-002-SIZE",
    name="Segment 1 size",
    category=CAT,
    reference="Media segment byte size",
)
def check_seg1_size(mpd, segments=None, init_data=None):
    ref = "Media segment byte size"
    segs = _segments(segments)
    if len(segs) < 2:
        return _skip("SEG-MEDIA-002-SIZE", "Segment 1 size", ref)
    num, raw, boxes = segs[1]
    if raw is None:
        return _skip("SEG-MEDIA-002-SIZE", "Segment 1 size", ref)
    return ValidationResult(
        id="SEG-MEDIA-002-SIZE",
        name="Segment 1 size",
        status=RuleStatus.PASS,
        value=f"{len(raw)} bytes",
        reference=ref,
    )


@register_rule(
    id="SEG-MEDIA-003-SIZE",
    name="Segment 2 size",
    category=CAT,
    reference="Media segment byte size",
)
def check_seg2_size(mpd, segments=None, init_data=None):
    ref = "Media segment byte size"
    segs = _segments(segments)
    if len(segs) < 3:
        return _skip("SEG-MEDIA-003-SIZE", "Segment 2 size", ref)
    num, raw, boxes = segs[2]
    if raw is None:
        return _skip("SEG-MEDIA-003-SIZE", "Segment 2 size", ref)
    return ValidationResult(
        id="SEG-MEDIA-003-SIZE",
        name="Segment 2 size",
        status=RuleStatus.PASS,
        value=f"{len(raw)} bytes",
        reference=ref,
    )
