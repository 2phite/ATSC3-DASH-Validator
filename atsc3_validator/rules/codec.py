"""Codec rules — codec string and hvcC box checks (mixed XML + binary)."""

from atsc3_validator.models import RuleStatus, ValidationResult
from atsc3_validator.rules.base import register_rule

CAT = "Codec"


def _hvcc(init_data):
    if init_data and isinstance(init_data, dict):
        return init_data.get("hvcc")
    return None


def _skip(rule_id, name, ref):
    return ValidationResult(
        id=rule_id, name=name,
        status=RuleStatus.WARN, reference=ref,
        detail="Init segment not available for codec inspection",
    )


@register_rule(
    id="CODEC-001",
    name="Codec string present",
    category=CAT,
    reference="ISO 23009-1: @codecs shall be present per RFC 6381",
)
def check_codec_string(mpd, segments=None, init_data=None):
    ref = "ISO 23009-1: @codecs shall be present per RFC 6381"
    video = mpd.xpath(
        "//mpd:AdaptationSet[@contentType='video']"
    )
    codec = None
    if video:
        codec = video[0].get("codecs")
        if not codec:
            for r in video[0]:
                codec = r.get("codecs")
                if codec:
                    break
    ok = codec is not None and len(codec) > 0
    return ValidationResult(
        id="CODEC-001",
        name="Codec string present",
        status=RuleStatus.PASS if ok else RuleStatus.FAIL,
        value=codec,
        reference=ref,
    )


@register_rule(
    id="CODEC-002",
    name="hvcC box decodable",
    category=CAT,
    reference="ISO 14496-15: hvcC shall be decodable",
)
def check_hvcc_decodable(mpd, segments=None, init_data=None):
    ref = "ISO 14496-15: hvcC shall be decodable"
    hvcc = _hvcc(init_data)
    if not hvcc:
        return _skip("CODEC-002", "hvcC box decodable", ref)
    return ValidationResult(
        id="CODEC-002",
        name="hvcC box decodable",
        status=RuleStatus.PASS,
        value=f"{hvcc.get('raw_size', 0)} bytes",
        reference=ref,
    )


@register_rule(
    id="CODEC-005",
    name="HEVC profile from hvcC",
    category=CAT,
    reference="ISO 14496-15: Profile signaled in hvcC",
)
def check_hvcc_profile(mpd, segments=None, init_data=None):
    ref = "ISO 14496-15: Profile signaled in hvcC"
    hvcc = _hvcc(init_data)
    if not hvcc:
        return _skip("CODEC-005", "HEVC profile from hvcC", ref)
    return ValidationResult(
        id="CODEC-005",
        name="HEVC profile from hvcC",
        status=RuleStatus.PASS,
        value=(
            f"profile={hvcc['general_profile_idc']}, "
            f"tier={hvcc['general_tier_flag']}"
        ),
        reference=ref,
    )


@register_rule(
    id="CODEC-006",
    name="HEVC level from hvcC",
    category=CAT,
    reference="ISO 14496-15: Level signaled in hvcC",
)
def check_hvcc_level(mpd, segments=None, init_data=None):
    ref = "ISO 14496-15: Level signaled in hvcC"
    hvcc = _hvcc(init_data)
    if not hvcc:
        return _skip("CODEC-006", "HEVC level from hvcC", ref)
    lvl = hvcc["general_level_idc"]
    return ValidationResult(
        id="CODEC-006",
        name="HEVC level from hvcC",
        status=RuleStatus.PASS,
        value=f"level_idc={lvl} (Level {lvl / 30:.1f})",
        reference=ref,
    )


@register_rule(
    id="CODEC-007",
    name="hvcC has VPS/SPS/PPS arrays",
    category=CAT,
    reference="ISO 14496-15: VPS, SPS, PPS shall be present",
)
def check_nalu_arrays(mpd, segments=None, init_data=None):
    ref = "ISO 14496-15: VPS, SPS, PPS shall be present"
    hvcc = _hvcc(init_data)
    if not hvcc:
        return _skip("CODEC-007", "hvcC has VPS/SPS/PPS arrays", ref)
    count = hvcc.get("nalu_array_count", 0)
    ok = (
        hvcc.get("has_vps", False)
        and hvcc.get("has_sps", False)
        and hvcc.get("has_pps", False)
    )
    return ValidationResult(
        id="CODEC-007",
        name="hvcC has VPS/SPS/PPS arrays",
        status=RuleStatus.PASS if ok else RuleStatus.FAIL,
        value=f"{count} NALU arrays",
        reference=ref,
    )


@register_rule(
    id="CODEC-008",
    name="Resolution signaled in MPD",
    category=CAT,
    reference="ISO 23009-1: @width and @height should be signaled",
)
def check_resolution(mpd, segments=None, init_data=None):
    ref = "ISO 23009-1: @width and @height should be signaled"
    video = mpd.xpath(
        "//mpd:AdaptationSet[@contentType='video']"
    )
    if not video:
        return ValidationResult(
            id="CODEC-008",
            name="Resolution signaled in MPD",
            status=RuleStatus.FAIL,
            reference=ref,
            detail="No video AdaptationSet found",
        )
    w = video[0].get("width")
    h = video[0].get("height")
    ok = w is not None and h is not None
    return ValidationResult(
        id="CODEC-008",
        name="Resolution signaled in MPD",
        status=RuleStatus.PASS if ok else RuleStatus.FAIL,
        value=f"{w}x{h}" if ok else None,
        reference=ref,
    )
