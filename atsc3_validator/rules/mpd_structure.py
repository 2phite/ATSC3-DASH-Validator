"""MPD Structure rules — ISO 23009-1 checks."""

from atsc3_validator.models import RuleStatus, ValidationResult
from atsc3_validator.rules.base import register_rule

CAT = "MPD Structure"


@register_rule(
    id="DASH-MPD-001",
    name="Well-formed XML",
    category=CAT,
    reference="ISO 23009-1: MPD document shall be well-formed XML",
)
def check_wellformed(mpd, segments=None, init_data=None):
    # If we got here, lxml already parsed it successfully.
    return ValidationResult(
        id="DASH-MPD-001",
        name="Well-formed XML",
        status=RuleStatus.PASS,
        reference="ISO 23009-1: MPD document shall be well-formed XML",
    )


@register_rule(
    id="DASH-MPD-002",
    name="DASH namespace present",
    category=CAT,
    reference="ISO 23009-1: MPD root element shall use DASH namespace",
)
def check_namespace(mpd, segments=None, init_data=None):
    ns = mpd.root.nsmap.get(None, "")
    ok = ns == "urn:mpeg:dash:schema:mpd:2011"
    return ValidationResult(
        id="DASH-MPD-002",
        name="DASH namespace present",
        status=RuleStatus.PASS if ok else RuleStatus.FAIL,
        value=ns or "(none)",
        reference="ISO 23009-1: MPD root element shall use DASH namespace",
        detail=None if ok else f"Expected urn:mpeg:dash:schema:mpd:2011, got {ns!r}",
    )


@register_rule(
    id="DASH-MPD-003",
    name="@type attribute present",
    category=CAT,
    reference="ISO 23009-1: @type shall be static or dynamic",
)
def check_type(mpd, segments=None, init_data=None):
    val = mpd.attr("type")
    ok = val in ("static", "dynamic")
    return ValidationResult(
        id="DASH-MPD-003",
        name="@type attribute present",
        status=RuleStatus.PASS if ok else RuleStatus.FAIL,
        value=val,
        reference="ISO 23009-1: @type shall be static or dynamic",
        detail=None if ok else f"@type is {val!r}, expected 'static' or 'dynamic'",
    )


@register_rule(
    id="DASH-MPD-004",
    name="@profiles attribute present",
    category=CAT,
    reference="ISO 23009-1: @profiles shall be present and identify conformance points",
)
def check_profiles(mpd, segments=None, init_data=None):
    val = mpd.attr("profiles")
    ok = val is not None and len(val.strip()) > 0
    return ValidationResult(
        id="DASH-MPD-004",
        name="@profiles attribute present",
        status=RuleStatus.PASS if ok else RuleStatus.FAIL,
        value=val,
        reference="ISO 23009-1: @profiles shall be present and identify conformance points",
    )


@register_rule(
    id="DASH-MPD-005",
    name="@minBufferTime present",
    category=CAT,
    reference="ISO 23009-1: @minBufferTime is a required attribute on MPD element",
)
def check_min_buffer_time(mpd, segments=None, init_data=None):
    val = mpd.attr("minBufferTime")
    ok = val is not None
    return ValidationResult(
        id="DASH-MPD-005",
        name="@minBufferTime present",
        status=RuleStatus.PASS if ok else RuleStatus.FAIL,
        value=val,
        reference="ISO 23009-1: @minBufferTime is a required attribute on MPD element",
    )


@register_rule(
    id="DASH-MPD-009",
    name="SegmentTemplate present",
    category=CAT,
    reference="ISO 23009-1: SegmentTemplate provides URL templates for segment access",
)
def check_segment_template(mpd, segments=None, init_data=None):
    found = mpd.xpath("//mpd:SegmentTemplate")
    ok = len(found) > 0
    return ValidationResult(
        id="DASH-MPD-009",
        name="SegmentTemplate present",
        status=RuleStatus.PASS if ok else RuleStatus.FAIL,
        reference="ISO 23009-1: SegmentTemplate provides URL templates for segment access",
    )


@register_rule(
    id="DASH-MPD-012",
    name="@availabilityStartTime present (dynamic)",
    category=CAT,
    reference="ISO 23009-1: @availabilityStartTime required for dynamic MPD",
)
def check_availability_start_time(mpd, segments=None, init_data=None):
    mpd_type = mpd.attr("type")
    val = mpd.attr("availabilityStartTime")
    if mpd_type != "dynamic":
        return ValidationResult(
            id="DASH-MPD-012",
            name="@availabilityStartTime present (dynamic)",
            status=RuleStatus.PASS,
            value="N/A (static MPD)",
            reference="ISO 23009-1: @availabilityStartTime required for dynamic MPD",
        )
    ok = val is not None
    return ValidationResult(
        id="DASH-MPD-012",
        name="@availabilityStartTime present (dynamic)",
        status=RuleStatus.PASS if ok else RuleStatus.FAIL,
        value=val,
        reference="ISO 23009-1: @availabilityStartTime required for dynamic MPD",
    )


@register_rule(
    id="DASH-MPD-014",
    name="UTCTiming element present",
    category=CAT,
    reference="DASH-IF IOP: UTCTiming element recommended for clock synchronization",
)
def check_utc_timing(mpd, segments=None, init_data=None):
    found = mpd.xpath("//mpd:UTCTiming")
    scheme = None
    if found:
        scheme = found[0].get("schemeIdUri")
    ok = len(found) > 0
    return ValidationResult(
        id="DASH-MPD-014",
        name="UTCTiming element present",
        status=RuleStatus.PASS if ok else RuleStatus.WARN,
        value=scheme,
        reference="DASH-IF IOP: UTCTiming element recommended for clock synchronization",
    )


@register_rule(
    id="DASH-MPD-018",
    name="@codecs attribute present",
    category=CAT,
    reference="ISO 23009-1: @codecs shall signal codec per RFC 6381",
)
def check_codecs(mpd, segments=None, init_data=None):
    adaptation_sets = mpd.xpath("//mpd:AdaptationSet")
    codecs_found = []
    for a in adaptation_sets:
        c = a.get("codecs")
        if c:
            codecs_found.append(c)
        for r in a.findall("{urn:mpeg:dash:schema:mpd:2011}Representation"):
            rc = r.get("codecs")
            if rc:
                codecs_found.append(rc)
    ok = len(codecs_found) > 0
    return ValidationResult(
        id="DASH-MPD-018",
        name="@codecs attribute present",
        status=RuleStatus.PASS if ok else RuleStatus.FAIL,
        value=", ".join(codecs_found) if codecs_found else None,
        reference="ISO 23009-1: @codecs shall signal codec per RFC 6381",
    )


@register_rule(
    id="DASH-MPD-019",
    name="@startWithSAP valid",
    category=CAT,
    reference="DASH-IF IOP: @startWithSAP recommended for random access",
)
def check_start_with_sap(mpd, segments=None, init_data=None):
    adaptation_sets = mpd.xpath("//mpd:AdaptationSet[@startWithSAP]")
    if not adaptation_sets:
        return ValidationResult(
            id="DASH-MPD-019",
            name="@startWithSAP valid",
            status=RuleStatus.WARN,
            reference="DASH-IF IOP: @startWithSAP recommended for random access",
            detail="No AdaptationSet has @startWithSAP",
        )
    values = [a.get("startWithSAP") for a in adaptation_sets]
    valid_values = {"1", "2", "3", "4", "5", "6"}
    ok = all(v in valid_values for v in values)
    return ValidationResult(
        id="DASH-MPD-019",
        name="@startWithSAP valid",
        status=RuleStatus.PASS if ok else RuleStatus.FAIL,
        value=", ".join(set(values)),
        reference="DASH-IF IOP: @startWithSAP recommended for random access",
    )
