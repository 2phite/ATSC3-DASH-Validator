"""ATSC3 HEVC (A/341) rules — binary init segment checks."""

from atsc3_validator.models import RuleStatus, ValidationResult
from atsc3_validator.rules.base import register_rule

CAT = "ATSC3 HEVC (A/341)"


def _hvcc(init_data):
    """Extract hvcC dict from init_data, or None."""
    if init_data and isinstance(init_data, dict):
        return init_data.get("hvcc")
    return None


def _skip(rule_id, rule_name, ref):
    return ValidationResult(
        id=rule_id, name=rule_name,
        status=RuleStatus.WARN, reference=ref,
        detail="Init segment not available for binary inspection",
    )


@register_rule(
    id="ATSC-HEVC-001",
    name="hvcC configurationVersion = 1",
    category=CAT,
    reference=(
        "ISO 14496-15: HEVCDecoderConfigurationRecord "
        "configurationVersion shall be 1"
    ),
)
def check_hvcc_version(mpd, segments=None, init_data=None):
    ref = (
        "ISO 14496-15: HEVCDecoderConfigurationRecord "
        "configurationVersion shall be 1"
    )
    hvcc = _hvcc(init_data)
    if not hvcc:
        return _skip("ATSC-HEVC-001", "hvcC configurationVersion = 1", ref)
    ver = hvcc.get("config_version")
    ok = ver == 1
    return ValidationResult(
        id="ATSC-HEVC-001",
        name="hvcC configurationVersion = 1",
        status=RuleStatus.PASS if ok else RuleStatus.FAIL,
        reference=ref,
        detail=None if ok else f"configurationVersion={ver}",
    )


@register_rule(
    id="ATSC-HEVC-002",
    name="HEVC profile [A/341 Sec 6.2.3]",
    category=CAT,
    reference=(
        "A/341 Sec 6.2.3: Profile shall be Main (1) or Main 10 (2)"
    ),
)
def check_hevc_profile(mpd, segments=None, init_data=None):
    ref = "A/341 Sec 6.2.3: Profile shall be Main (1) or Main 10 (2)"
    hvcc = _hvcc(init_data)
    if not hvcc:
        return _skip("ATSC-HEVC-002", "HEVC profile [A/341 Sec 6.2.3]", ref)
    p = hvcc.get("general_profile_idc")
    names = {1: "Main", 2: "Main 10"}
    ok = p in (1, 2)
    return ValidationResult(
        id="ATSC-HEVC-002",
        name="HEVC profile [A/341 Sec 6.2.3]",
        status=RuleStatus.PASS if ok else RuleStatus.FAIL,
        value=f"profile_idc={p} ({names.get(p, 'unknown')})",
        reference=ref,
    )


@register_rule(
    id="ATSC-HEVC-004",
    name="Main Tier [A/341 Sec 6.2.3]",
    category=CAT,
    reference="A/341 Sec 6.2.3: Tier shall be Main (tier_flag=0)",
)
def check_hevc_tier(mpd, segments=None, init_data=None):
    ref = "A/341 Sec 6.2.3: Tier shall be Main (tier_flag=0)"
    hvcc = _hvcc(init_data)
    if not hvcc:
        return _skip("ATSC-HEVC-004", "Main Tier [A/341 Sec 6.2.3]", ref)
    t = hvcc.get("general_tier_flag")
    ok = t == 0
    return ValidationResult(
        id="ATSC-HEVC-004",
        name="Main Tier [A/341 Sec 6.2.3]",
        status=RuleStatus.PASS if ok else RuleStatus.FAIL,
        value=f"tier_flag={t} ({'Main' if t == 0 else 'High'})",
        reference=ref,
    )


@register_rule(
    id="ATSC-HEVC-005",
    name="HEVC level <= 5.2 [A/341 Sec 6.2.3]",
    category=CAT,
    reference=(
        "A/341 Sec 6.2.3: Level shall not exceed 5.2 "
        "(level_idc <= 156)"
    ),
)
def check_hevc_level(mpd, segments=None, init_data=None):
    ref = "A/341 Sec 6.2.3: Level shall not exceed 5.2 (level_idc <= 156)"
    hvcc = _hvcc(init_data)
    if not hvcc:
        return _skip("ATSC-HEVC-005", "HEVC level <= 5.2 [A/341 Sec 6.2.3]", ref)
    lvl = hvcc.get("general_level_idc", 0)
    ok = lvl <= 156
    level_str = f"{lvl / 30:.1f}"
    return ValidationResult(
        id="ATSC-HEVC-005",
        name="HEVC level <= 5.2 [A/341 Sec 6.2.3]",
        status=RuleStatus.PASS if ok else RuleStatus.FAIL,
        value=f"level_idc={lvl} (Level {level_str})",
        reference=ref,
    )


@register_rule(
    id="ATSC-HEVC-006",
    name="Chroma format 4:2:0 [A/341 Sec 6.2.3]",
    category=CAT,
    reference=(
        "A/341 Sec 6.2.3: Chroma format shall be 4:2:0 "
        "(chroma_format_idc=1)"
    ),
)
def check_hevc_chroma(mpd, segments=None, init_data=None):
    ref = (
        "A/341 Sec 6.2.3: Chroma format shall be 4:2:0 "
        "(chroma_format_idc=1)"
    )
    hvcc = _hvcc(init_data)
    if not hvcc:
        return _skip("ATSC-HEVC-006", "Chroma format 4:2:0 [A/341 Sec 6.2.3]", ref)
    c = hvcc.get("chroma_format_idc")
    ok = c == 1
    return ValidationResult(
        id="ATSC-HEVC-006",
        name="Chroma format 4:2:0 [A/341 Sec 6.2.3]",
        status=RuleStatus.PASS if ok else RuleStatus.FAIL,
        value=f"chroma_format_idc={c}",
        reference=ref,
    )


@register_rule(
    id="ATSC-HEVC-007",
    name="Bit depth valid [A/341 Sec 6.1]",
    category=CAT,
    reference=(
        "A/341 Sec 6.1: Bit depth shall be 8 or 10, "
        "luma and chroma identical"
    ),
)
def check_hevc_bit_depth(mpd, segments=None, init_data=None):
    ref = "A/341 Sec 6.1: Bit depth shall be 8 or 10, luma and chroma identical"
    hvcc = _hvcc(init_data)
    if not hvcc:
        return _skip("ATSC-HEVC-007", "Bit depth valid [A/341 Sec 6.1]", ref)
    luma = hvcc.get("bit_depth_luma", 0)
    chroma = hvcc.get("bit_depth_chroma", 0)
    ok = luma in (8, 10) and luma == chroma
    return ValidationResult(
        id="ATSC-HEVC-007",
        name="Bit depth valid [A/341 Sec 6.1]",
        status=RuleStatus.PASS if ok else RuleStatus.FAIL,
        value=f"{luma}-bit (luma={luma - 8}, chroma={chroma - 8})",
        reference=ref,
    )


@register_rule(
    id="ATSC-HEVC-008",
    name="4-byte NAL length prefix [Sec 5.3.2.8]",
    category=CAT,
    reference=(
        "DASH-IF IOP for ATSC3 Sec 5.3.2.8: "
        "NAL length prefix shall be 4 bytes"
    ),
)
def check_nal_length(mpd, segments=None, init_data=None):
    ref = "DASH-IF IOP for ATSC3 Sec 5.3.2.8: NAL length prefix shall be 4 bytes"
    hvcc = _hvcc(init_data)
    if not hvcc:
        return _skip("ATSC-HEVC-008", "4-byte NAL length prefix [Sec 5.3.2.8]", ref)
    lsm = hvcc.get("length_size_minus_one")
    ok = lsm == 3
    return ValidationResult(
        id="ATSC-HEVC-008",
        name="4-byte NAL length prefix [Sec 5.3.2.8]",
        status=RuleStatus.PASS if ok else RuleStatus.FAIL,
        value=f"lengthSizeMinusOne={lsm}",
        reference=ref,
    )


@register_rule(
    id="ATSC-HEVC-009a",
    name="VPS present in hvcC",
    category=CAT,
    reference=(
        "ISO 14496-15: VPS shall be present in "
        "HEVCDecoderConfigurationRecord"
    ),
)
def check_vps(mpd, segments=None, init_data=None):
    ref = "ISO 14496-15: VPS shall be present in HEVCDecoderConfigurationRecord"
    hvcc = _hvcc(init_data)
    if not hvcc:
        return _skip("ATSC-HEVC-009a", "VPS present in hvcC", ref)
    ok = hvcc.get("has_vps", False)
    return ValidationResult(
        id="ATSC-HEVC-009a",
        name="VPS present in hvcC",
        status=RuleStatus.PASS if ok else RuleStatus.FAIL,
        reference=ref,
    )


@register_rule(
    id="ATSC-HEVC-009b",
    name="SPS present in hvcC",
    category=CAT,
    reference=(
        "ISO 14496-15: SPS shall be present in "
        "HEVCDecoderConfigurationRecord"
    ),
)
def check_sps(mpd, segments=None, init_data=None):
    ref = "ISO 14496-15: SPS shall be present in HEVCDecoderConfigurationRecord"
    hvcc = _hvcc(init_data)
    if not hvcc:
        return _skip("ATSC-HEVC-009b", "SPS present in hvcC", ref)
    ok = hvcc.get("has_sps", False)
    return ValidationResult(
        id="ATSC-HEVC-009b",
        name="SPS present in hvcC",
        status=RuleStatus.PASS if ok else RuleStatus.FAIL,
        reference=ref,
    )


@register_rule(
    id="ATSC-HEVC-010",
    name="hev1 sample entry box [Sec 5.3.2.3]",
    category=CAT,
    reference=(
        "DASH-IF IOP for ATSC3 Sec 5.3.2.3: "
        "Sample entry box type shall be hev1"
    ),
)
def check_sample_entry_type(mpd, segments=None, init_data=None):
    ref = "DASH-IF IOP for ATSC3 Sec 5.3.2.3: Sample entry box type shall be hev1"
    hvcc = _hvcc(init_data)
    if not hvcc:
        return _skip("ATSC-HEVC-010", "hev1 sample entry box [Sec 5.3.2.3]", ref)
    t = hvcc.get("sample_entry_type", "")
    ok = t == "hev1"
    return ValidationResult(
        id="ATSC-HEVC-010",
        name="hev1 sample entry box [Sec 5.3.2.3]",
        status=RuleStatus.PASS if ok else RuleStatus.FAIL,
        reference=ref,
    )
