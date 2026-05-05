"""XSD Schema rules — structural and type validation."""

import re
from atsc3_validator.models import RuleStatus, ValidationResult
from atsc3_validator.rules.base import register_rule

CAT = "XSD Schema"

# ISO 8601 duration pattern
_DURATION_RE = re.compile(
    r"^-?P(?:\d+Y)?(?:\d+M)?(?:\d+D)?"
    r"(?:T(?:\d+H)?(?:\d+M)?(?:\d+(?:\.\d+)?S)?)?$"
)


def _is_valid_duration(val: str) -> bool:
    if not val:
        return False
    return bool(_DURATION_RE.match(val)) and val != "P" and val != "PT"


@register_rule(
    id="XSD-MPD-001",
    name="@profiles present (required)",
    category=CAT,
    reference="XSD: @profiles is a required attribute (xs:string)",
)
def check_profiles_xsd(mpd, segments=None, init_data=None):
    val = mpd.attr("profiles")
    ok = val is not None and len(val.strip()) > 0
    return ValidationResult(
        id="XSD-MPD-001",
        name="@profiles present (required)",
        status=RuleStatus.PASS if ok else RuleStatus.FAIL,
        value=val,
        reference="XSD: @profiles is a required attribute (xs:string)",
    )


@register_rule(
    id="XSD-MPD-002",
    name="@minBufferTime valid duration",
    category=CAT,
    reference="XSD: @minBufferTime is required and shall be valid xs:duration",
)
def check_min_buffer_time_xsd(mpd, segments=None, init_data=None):
    val = mpd.attr("minBufferTime")
    if val is None:
        return ValidationResult(
            id="XSD-MPD-002",
            name="@minBufferTime valid duration",
            status=RuleStatus.FAIL,
            reference="XSD: @minBufferTime is required and shall be valid xs:duration",
            detail="@minBufferTime is missing",
        )
    ok = _is_valid_duration(val)
    return ValidationResult(
        id="XSD-MPD-002",
        name="@minBufferTime valid duration",
        status=RuleStatus.PASS if ok else RuleStatus.FAIL,
        value=val,
        reference="XSD: @minBufferTime is required and shall be valid xs:duration",
        detail=None if ok else f"{val!r} is not a valid xs:duration",
    )


@register_rule(
    id="XSD-MPD-003",
    name="@type valid PresentationType",
    category=CAT,
    reference='XSD: @type shall be "static" or "dynamic" (PresentationType enum)',
)
def check_type_xsd(mpd, segments=None, init_data=None):
    val = mpd.attr("type")
    if val is None:
        display = "static (default)"
        ok = True
    else:
        display = val
        ok = val in ("static", "dynamic")
    return ValidationResult(
        id="XSD-MPD-003",
        name="@type valid PresentationType",
        status=RuleStatus.PASS if ok else RuleStatus.FAIL,
        value=f"{display} (defaults to static if absent)",
        reference='XSD: @type shall be "static" or "dynamic" (PresentationType enum)',
    )


@register_rule(
    id="XSD-R1.0",
    name="Dynamic MPD has @availabilityStartTime",
    category=CAT,
    reference="Schematron R1.0: Dynamic MPD shall have @availabilityStartTime",
)
def check_dynamic_ast(mpd, segments=None, init_data=None):
    mpd_type = mpd.attr("type")
    if mpd_type != "dynamic":
        return ValidationResult(
            id="XSD-R1.0",
            name="Dynamic MPD has @availabilityStartTime",
            status=RuleStatus.PASS,
            value="N/A (static MPD)",
            reference="Schematron R1.0: Dynamic MPD shall have @availabilityStartTime",
        )
    ok = mpd.attr("availabilityStartTime") is not None
    return ValidationResult(
        id="XSD-R1.0",
        name="Dynamic MPD has @availabilityStartTime",
        status=RuleStatus.PASS if ok else RuleStatus.FAIL,
        reference="Schematron R1.0: Dynamic MPD shall have @availabilityStartTime",
    )


@register_rule(
    id="XSD-MPD-004",
    name="At least one Period element",
    category=CAT,
    reference="XSD: At least one Period child element required (minOccurs=1)",
)
def check_period_count(mpd, segments=None, init_data=None):
    periods = mpd.xpath("//mpd:Period")
    count = len(periods)
    ok = count >= 1
    return ValidationResult(
        id="XSD-MPD-004",
        name="At least one Period element",
        status=RuleStatus.PASS if ok else RuleStatus.FAIL,
        value=f"{count} period(s)",
        reference="XSD: At least one Period child element required (minOccurs=1)",
    )


@register_rule(
    id="XSD-DUR-001",
    name="@timeShiftBufferDepth valid duration",
    category=CAT,
    reference="XSD: @timeShiftBufferDepth shall be valid xs:duration if present",
)
def check_tsbd_duration(mpd, segments=None, init_data=None):
    val = mpd.attr("timeShiftBufferDepth")
    if val is None:
        return ValidationResult(
            id="XSD-DUR-001",
            name="@timeShiftBufferDepth valid duration",
            status=RuleStatus.PASS,
            value="(not present)",
            reference="XSD: @timeShiftBufferDepth shall be valid xs:duration if present",
        )
    ok = _is_valid_duration(val)
    return ValidationResult(
        id="XSD-DUR-001",
        name="@timeShiftBufferDepth valid duration",
        status=RuleStatus.PASS if ok else RuleStatus.FAIL,
        value=val,
        reference="XSD: @timeShiftBufferDepth shall be valid xs:duration if present",
    )


@register_rule(
    id="XSD-DUR-002",
    name="@maxSegmentDuration valid duration",
    category=CAT,
    reference="XSD: @maxSegmentDuration shall be valid xs:duration if present",
)
def check_max_seg_duration(mpd, segments=None, init_data=None):
    val = mpd.attr("maxSegmentDuration")
    if val is None:
        return ValidationResult(
            id="XSD-DUR-002",
            name="@maxSegmentDuration valid duration",
            status=RuleStatus.PASS,
            value="(not present)",
            reference="XSD: @maxSegmentDuration shall be valid xs:duration if present",
        )
    ok = _is_valid_duration(val)
    return ValidationResult(
        id="XSD-DUR-002",
        name="@maxSegmentDuration valid duration",
        status=RuleStatus.PASS if ok else RuleStatus.FAIL,
        value=val,
        reference="XSD: @maxSegmentDuration shall be valid xs:duration if present",
    )


@register_rule(
    id="XSD-VALID",
    name="MPD structure valid (XSD equivalent)",
    category=CAT,
    reference="All XSD structural checks passed",
)
def check_xsd_aggregate(mpd, segments=None, init_data=None):
    # Run the other XSD checks to see if they all pass.
    checks = [
        check_profiles_xsd,
        check_min_buffer_time_xsd,
        check_type_xsd,
        check_dynamic_ast,
        check_period_count,
        check_tsbd_duration,
        check_max_seg_duration,
    ]
    all_pass = True
    for fn in checks:
        r = fn(mpd, segments=segments, init_data=init_data)
        if r.status != RuleStatus.PASS:
            all_pass = False
            break
    return ValidationResult(
        id="XSD-VALID",
        name="MPD structure valid (XSD equivalent)",
        status=RuleStatus.PASS if all_pass else RuleStatus.FAIL,
        value="All structural checks passed" if all_pass else "Some checks failed",
        reference="All XSD structural checks passed",
    )
