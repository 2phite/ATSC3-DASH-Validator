"""Timing rules — tfdt continuity and monotonicity checks."""

from atsc3_validator.models import RuleStatus, ValidationResult
from atsc3_validator.rules.base import register_rule
from atsc3_validator.segment import parse_tfdt

CAT = "Timing"


def _get_tfdts(segments):
    """Extract tfdt values from media segments."""
    if not segments or not isinstance(segments, dict):
        return []
    media = segments.get("media_segments", [])
    tfdts = []
    for num, raw, boxes in media:
        if boxes is None:
            continue
        for b in boxes:
            tfdt_box = b.find("tfdt")
            if tfdt_box:
                val = parse_tfdt(tfdt_box.data)
                if val is not None:
                    tfdts.append((num, val))
                break
    return tfdts


def _skip(rule_id, name, ref):
    return ValidationResult(
        id=rule_id, name=name,
        status=RuleStatus.WARN, reference=ref,
        detail="Segment data not available for timing checks",
    )


@register_rule(
    id="TIMING-001",
    name="Segment 1 tfdt continuity",
    category=CAT,
    reference="ISO 14496-12: tfdt shall be continuous across segments",
)
def check_tfdt_seg1(mpd, segments=None, init_data=None):
    ref = "ISO 14496-12: tfdt shall be continuous across segments"
    tfdts = _get_tfdts(segments)
    if len(tfdts) < 2:
        return _skip("TIMING-001", "Segment 1 tfdt continuity", ref)

    # Get expected duration from MPD
    duration = 0
    if segments and isinstance(segments, dict):
        duration = segments.get("video_duration", 0)

    actual = tfdts[1][1]
    expected = tfdts[0][1] + duration
    ok = actual == expected if duration > 0 else True
    return ValidationResult(
        id="TIMING-001",
        name="Segment 1 tfdt continuity",
        status=RuleStatus.PASS if ok else RuleStatus.FAIL,
        value=f"tfdt={actual}, expected={expected}",
        reference=ref,
    )


@register_rule(
    id="TIMING-002",
    name="Segment 2 tfdt continuity",
    category=CAT,
    reference="ISO 14496-12: tfdt shall be continuous across segments",
)
def check_tfdt_seg2(mpd, segments=None, init_data=None):
    ref = "ISO 14496-12: tfdt shall be continuous across segments"
    tfdts = _get_tfdts(segments)
    if len(tfdts) < 3:
        return _skip("TIMING-002", "Segment 2 tfdt continuity", ref)

    duration = 0
    if segments and isinstance(segments, dict):
        duration = segments.get("video_duration", 0)

    actual = tfdts[2][1]
    expected = tfdts[1][1] + duration
    ok = actual == expected if duration > 0 else True
    return ValidationResult(
        id="TIMING-002",
        name="Segment 2 tfdt continuity",
        status=RuleStatus.PASS if ok else RuleStatus.FAIL,
        value=f"tfdt={actual}, expected={expected}",
        reference=ref,
    )


@register_rule(
    id="TIMING-MONO",
    name="tfdt monotonically increasing",
    category=CAT,
    reference="ISO 14496-12: baseMediaDecodeTime shall increase monotonically",
)
def check_tfdt_monotonic(mpd, segments=None, init_data=None):
    ref = "ISO 14496-12: baseMediaDecodeTime shall increase monotonically"
    tfdts = _get_tfdts(segments)
    if len(tfdts) < 2:
        return _skip("TIMING-MONO", "tfdt monotonically increasing", ref)
    ok = all(
        tfdts[i][1] < tfdts[i + 1][1]
        for i in range(len(tfdts) - 1)
    )
    return ValidationResult(
        id="TIMING-MONO",
        name="tfdt monotonically increasing",
        status=RuleStatus.PASS if ok else RuleStatus.FAIL,
        reference=ref,
    )
