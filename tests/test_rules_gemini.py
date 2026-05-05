"""Tests for Gemini Tier A rules — spot-checks with synthetic MPD snippets."""

from atsc3_validator.parser import MPDParser
from atsc3_validator.models import RuleStatus
from atsc3_validator.rules.base import get_all_rules
import atsc3_validator.rules  # noqa: F401


def _mpd(body="", attrs=""):
    """Build a minimal MPD with custom attributes and body."""
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<MPD xmlns="urn:mpeg:dash:schema:mpd:2011"'
        ' type="dynamic"'
        ' profiles="urn:mpeg:dash:profile:isoff-live:2011,'
        'urn:mpeg:dash:profile:isoff-broadcast:2015,'
        'http://dashif.org/guidelines/dash-atsc-main"'
        ' minimumUpdatePeriod="PT0S"'
        ' minBufferTime="PT2S"'
        ' availabilityStartTime="2026-01-01T00:00:00Z"'
        ' publishTime="2026-01-01T00:00:00Z"'
        f' {attrs}>'
        f'{body}'
        '</MPD>'
    )
    return MPDParser.from_string(xml)


def _run_rule(rule_id, mpd):
    """Run a single rule by ID and return its result."""
    for rule in get_all_rules():
        if rule["id"] == rule_id:
            return rule["func"](mpd)
    raise ValueError(f"Rule {rule_id} not found")


# ---------------------------------------------------------------------------
# Rule count regression
# ---------------------------------------------------------------------------

def test_rule_count():
    """Ensure total registered rule count hasn't regressed."""
    rules = get_all_rules()
    assert len(rules) >= 141, f"Expected >= 141 rules, got {len(rules)}"


# ---------------------------------------------------------------------------
# MPD-MINUPDATEPERIOD-001: minimumUpdatePeriod shall be PT0S
# ---------------------------------------------------------------------------

def test_mup_zero_passes():
    mpd = _mpd()  # has minimumUpdatePeriod="PT0S"
    r = _run_rule("MPD-MINUPDATEPERIOD-001", mpd)
    assert r.status == RuleStatus.PASS


def test_mup_nonzero_fails():
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<MPD xmlns="urn:mpeg:dash:schema:mpd:2011" type="dynamic"'
        ' profiles="urn:mpeg:dash:profile:isoff-live:2011"'
        ' minimumUpdatePeriod="PT2S" minBufferTime="PT2S"'
        ' availabilityStartTime="2026-01-01T00:00:00Z">'
        '</MPD>'
    )
    mpd = MPDParser.from_string(xml)
    r = _run_rule("MPD-MINUPDATEPERIOD-001", mpd)
    assert r.status == RuleStatus.FAIL


# ---------------------------------------------------------------------------
# BASEURL-RELATIVE-001: BaseURL shall be relative
# ---------------------------------------------------------------------------

def test_relative_baseurl_passes():
    mpd = _mpd(body='<BaseURL>segments/</BaseURL>')
    r = _run_rule("BASEURL-RELATIVE-001", mpd)
    assert r.status == RuleStatus.PASS


def test_absolute_baseurl_fails():
    mpd = _mpd(body='<BaseURL>http://cdn.example.com/</BaseURL>')
    r = _run_rule("BASEURL-RELATIVE-001", mpd)
    assert r.status == RuleStatus.FAIL


# ---------------------------------------------------------------------------
# AC4-MIMETYPE-001: AC-4 audio shall use audio/mp4
# ---------------------------------------------------------------------------

def test_ac4_correct_mimetype_passes():
    body = (
        '<Period id="p0"><AdaptationSet contentType="audio"'
        ' mimeType="audio/mp4" codecs="ac-4.02.01.03">'
        '<Representation id="a0" bandwidth="128000"/>'
        '</AdaptationSet></Period>'
    )
    mpd = _mpd(body=body)
    r = _run_rule("AC4-MIMETYPE-001", mpd)
    assert r.status == RuleStatus.PASS


def test_ac4_wrong_mimetype_fails():
    body = (
        '<Period id="p0"><AdaptationSet contentType="audio"'
        ' mimeType="audio/ac4" codecs="ac-4.02.01.03">'
        '<Representation id="a0" bandwidth="128000"/>'
        '</AdaptationSet></Period>'
    )
    mpd = _mpd(body=body)
    r = _run_rule("AC4-MIMETYPE-001", mpd)
    assert r.status == RuleStatus.FAIL


# ---------------------------------------------------------------------------
# CC-CODECS-ISOBMFF-001: Caption codecs shall be stpp or sbtt
# ---------------------------------------------------------------------------

def test_caption_stpp_passes():
    body = (
        '<Period id="p0"><AdaptationSet contentType="text"'
        ' mimeType="application/mp4" codecs="stpp.ttml.im1t">'
        '<Representation id="c0" bandwidth="1000"/>'
        '</AdaptationSet></Period>'
    )
    mpd = _mpd(body=body)
    r = _run_rule("CC-CODECS-ISOBMFF-001", mpd)
    assert r.status == RuleStatus.PASS


def test_caption_wrong_codec_fails():
    body = (
        '<Period id="p0"><AdaptationSet contentType="text"'
        ' mimeType="application/mp4" codecs="wvtt">'
        '<Representation id="c0" bandwidth="1000"/>'
        '</AdaptationSet></Period>'
    )
    mpd = _mpd(body=body)
    r = _run_rule("CC-CODECS-ISOBMFF-001", mpd)
    assert r.status == RuleStatus.FAIL


# ---------------------------------------------------------------------------
# VIDEO-SCANTYPE-001: @scanType progressive or interlaced
# ---------------------------------------------------------------------------

def test_scantype_progressive_passes():
    body = (
        '<Period id="p0"><AdaptationSet contentType="video"'
        ' mimeType="video/mp4">'
        '<Representation id="v0" bandwidth="5000000"'
        ' scanType="progressive"/>'
        '</AdaptationSet></Period>'
    )
    mpd = _mpd(body=body)
    r = _run_rule("VIDEO-SCANTYPE-001", mpd)
    assert r.status == RuleStatus.PASS


# ---------------------------------------------------------------------------
# PERIOD-NO-SEGMENTLIST-001: No SegmentList at Period level
# ---------------------------------------------------------------------------

def test_no_segmentlist_passes():
    body = '<Period id="p0"><AdaptationSet contentType="video"' \
           ' mimeType="video/mp4"><Representation id="v0"' \
           ' bandwidth="5000000"/></AdaptationSet></Period>'
    mpd = _mpd(body=body)
    r = _run_rule("PERIOD-NO-SEGMENTLIST-001", mpd)
    assert r.status == RuleStatus.PASS


# ---------------------------------------------------------------------------
# HTTPS-URL-001: URLs should use HTTPS
# ---------------------------------------------------------------------------

def test_http_url_warns():
    body = (
        '<BaseURL>http://cdn.example.com/</BaseURL>'
        '<Period id="p0"><AdaptationSet contentType="video"'
        ' mimeType="video/mp4"><Representation id="v0"'
        ' bandwidth="5000000"/></AdaptationSet></Period>'
    )
    mpd = _mpd(body=body)
    r = _run_rule("SEC-HTTP-001", mpd)
    assert r.status == RuleStatus.WARN


# ---------------------------------------------------------------------------
# XML-UTF8-001: XML encoding shall be UTF-8
# ---------------------------------------------------------------------------

def test_utf8_encoding_passes():
    mpd = _mpd()
    r = _run_rule("XML-UTF8-001", mpd)
    assert r.status == RuleStatus.PASS
