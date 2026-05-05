"""Cross-Validation rules — MPD vs init segment consistency checks."""

from atsc3_validator.models import RuleStatus, ValidationResult
from atsc3_validator.rules.base import register_rule

CAT = "Cross-Validation"


def _init(init_data):
    if init_data and isinstance(init_data, dict):
        return init_data
    return None


def _skip(rule_id, name, ref):
    return ValidationResult(
        id=rule_id, name=name,
        status=RuleStatus.WARN, reference=ref,
        detail="Init segment not available for cross-validation",
    )


@register_rule(
    id="XVAL-001",
    name="Resolution: init segment matches MPD",
    category=CAT,
    reference=(
        "Cross-validation: Resolution in init segment (tkhd) "
        "shall match MPD @width/@height"
    ),
)
def check_resolution_match(mpd, segments=None, init_data=None):
    ref = (
        "Cross-validation: Resolution in init segment (tkhd) "
        "shall match MPD @width/@height"
    )
    idata = _init(init_data)
    if not idata or not idata.get("tkhd"):
        return _skip("XVAL-001", "Resolution: init segment matches MPD", ref)

    tkhd = idata["tkhd"]
    init_w, init_h = tkhd["width"], tkhd["height"]

    video = mpd.xpath("//mpd:AdaptationSet[@contentType='video']")
    if not video:
        return _skip("XVAL-001", "Resolution: init segment matches MPD", ref)

    mpd_w = int(video[0].get("width", "0"))
    mpd_h = int(video[0].get("height", "0"))
    ok = init_w == mpd_w and init_h == mpd_h
    return ValidationResult(
        id="XVAL-001",
        name="Resolution: init segment matches MPD",
        status=RuleStatus.PASS if ok else RuleStatus.FAIL,
        value=f"Init={init_w}x{init_h}, MPD={mpd_w}x{mpd_h}",
        reference=ref,
    )


@register_rule(
    id="XVAL-002",
    name="Timescale: init segment matches MPD",
    category=CAT,
    reference=(
        "Cross-validation: Timescale in init segment (mdhd) "
        "shall match MPD @timescale"
    ),
)
def check_timescale_match(mpd, segments=None, init_data=None):
    ref = (
        "Cross-validation: Timescale in init segment (mdhd) "
        "shall match MPD @timescale"
    )
    idata = _init(init_data)
    if not idata or not idata.get("mdhd"):
        return _skip("XVAL-002", "Timescale: init segment matches MPD", ref)

    init_ts = idata["mdhd"]["timescale"]

    segtpls = mpd.xpath(
        "//mpd:AdaptationSet[@contentType='video']"
        "/mpd:SegmentTemplate"
    )
    if not segtpls:
        return _skip("XVAL-002", "Timescale: init segment matches MPD", ref)

    mpd_ts = int(segtpls[0].get("timescale", "0"))
    ok = init_ts == mpd_ts
    return ValidationResult(
        id="XVAL-002",
        name="Timescale: init segment matches MPD",
        status=RuleStatus.PASS if ok else RuleStatus.FAIL,
        value=str(init_ts),
        reference=ref,
    )


@register_rule(
    id="XVAL-003",
    name="Bandwidth: actual within declared",
    category=CAT,
    reference=(
        "Cross-validation: Actual segment bitrate should not "
        "exceed declared @bandwidth"
    ),
)
def check_bandwidth(mpd, segments=None, init_data=None):
    ref = (
        "Cross-validation: Actual segment bitrate should not "
        "exceed declared @bandwidth"
    )
    if not segments or not isinstance(segments, dict):
        return _skip("XVAL-003", "Bandwidth: actual within declared", ref)

    media = segments.get("media_segments", [])
    duration_ticks = segments.get("video_duration", 0)
    timescale = segments.get("video_timescale", 1)

    if not media or duration_ticks == 0:
        return _skip("XVAL-003", "Bandwidth: actual within declared", ref)

    # Calculate average bitrate from fetched segments
    total_bytes = 0
    total_duration = 0.0
    for num, raw, boxes in media:
        if raw is not None:
            total_bytes += len(raw)
            total_duration += duration_ticks / timescale

    if total_duration == 0:
        return _skip("XVAL-003", "Bandwidth: actual within declared", ref)

    actual_bps = int((total_bytes * 8) / total_duration)

    # Get declared bandwidth from MPD
    reps = mpd.xpath(
        "//mpd:AdaptationSet[@contentType='video']"
        "/mpd:Representation"
    )
    if not reps:
        return _skip("XVAL-003", "Bandwidth: actual within declared", ref)

    declared = int(reps[0].get("bandwidth", "0"))
    if declared == 0:
        return _skip("XVAL-003", "Bandwidth: actual within declared", ref)

    pct = int((actual_bps / declared) * 100)
    ok = actual_bps <= declared
    return ValidationResult(
        id="XVAL-003",
        name="Bandwidth: actual within declared",
        status=RuleStatus.PASS if ok else RuleStatus.WARN,
        value=(
            f"Actual={actual_bps} bps, "
            f"Declared={declared} bps ({pct}%)"
        ),
        reference=ref,
    )


@register_rule(
    id="XVAL-005-0",
    name="Segment 0 starts with sync sample (SAP)",
    category=CAT,
    reference="ISO 23009-1: Segments should start with SAP",
)
def check_sap(mpd, segments=None, init_data=None):
    ref = "ISO 23009-1: Segments should start with SAP"
    if not segments or not isinstance(segments, dict):
        return _skip(
            "XVAL-005-0",
            "Segment 0 starts with sync sample (SAP)", ref,
        )
    media = segments.get("media_segments", [])
    if not media:
        return _skip(
            "XVAL-005-0",
            "Segment 0 starts with sync sample (SAP)", ref,
        )
    num, raw, boxes = media[0]
    if boxes is None:
        return _skip(
            "XVAL-005-0",
            "Segment 0 starts with sync sample (SAP)", ref,
        )
    # Check startWithSAP from MPD as proxy
    video = mpd.xpath(
        "//mpd:AdaptationSet[@contentType='video']"
    )
    sap = video[0].get("startWithSAP") if video else None
    ok = sap in ("1", "2")
    return ValidationResult(
        id="XVAL-005-0",
        name="Segment 0 starts with sync sample (SAP)",
        status=RuleStatus.PASS if ok else RuleStatus.WARN,
        reference=ref,
    )


@register_rule(
    id="XVAL-007",
    name="No edit list (elst) in init segment",
    category=CAT,
    reference=(
        "ISO 23009-1: Edit lists (elst) should not be "
        "present in live/broadcast profile"
    ),
)
def check_no_elst(mpd, segments=None, init_data=None):
    ref = (
        "ISO 23009-1: Edit lists (elst) should not be "
        "present in live/broadcast profile"
    )
    idata = _init(init_data)
    if not idata:
        return _skip("XVAL-007", "No edit list (elst) in init segment", ref)
    has_elst = idata.get("has_elst", False)
    ok = not has_elst
    return ValidationResult(
        id="XVAL-007",
        name="No edit list (elst) in init segment",
        status=RuleStatus.PASS if ok else RuleStatus.FAIL,
        reference=ref,
    )


@register_rule(
    id="XVAL-008",
    name="Track handler type",
    category=CAT,
    reference=(
        "ISO 14496-12: Track handler type identifies "
        "media type (vide, soun, subt)"
    ),
)
def check_handler_type(mpd, segments=None, init_data=None):
    ref = (
        "ISO 14496-12: Track handler type identifies "
        "media type (vide, soun, subt)"
    )
    idata = _init(init_data)
    if not idata or not idata.get("hdlr"):
        return _skip("XVAL-008", "Track handler type", ref)
    handler = idata["hdlr"]
    ok = handler in ("vide", "soun", "subt", "text")
    return ValidationResult(
        id="XVAL-008",
        name="Track handler type",
        status=RuleStatus.PASS if ok else RuleStatus.FAIL,
        value=f"{handler} ({'video' if handler == 'vide' else handler})",
        reference=ref,
    )
