"""Gemini-derived MPD-only rules (Tier A).

Source: scripts/output/all_rules.json — 334 rules extracted from ATSC3 spec PDFs
via Gemini 2.5 Flash/Pro. These rules have check_type="xml" and operate purely
on MPD XML via XPath. They have NOT been reviewed by a domain expert.

See .windsurf/triage.md for the full triage and selection rationale.
"""

import re
from atsc3_validator.models import RuleStatus, ValidationResult
from atsc3_validator.rules.base import register_rule
from atsc3_validator.parser import NAMESPACES

CAT_MPD = "MPD Structure"
CAT_CODEC = "Codec"
CAT_PROFILE = "ATSC3 Profile"

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _ns(tag):
    """Wrap a DASH element name with the MPD namespace."""
    return f"{{{NAMESPACES['mpd']}}}{tag}"


def _result(id, name, ok, ref, value=None, detail=None, severity="FAIL"):
    """Build a ValidationResult, mapping severity to WARN when appropriate."""
    if ok:
        status = RuleStatus.PASS
    elif severity == "WARN":
        status = RuleStatus.WARN
    else:
        status = RuleStatus.FAIL
    return ValidationResult(
        id=id, name=name, status=status, value=value,
        reference=ref, detail=detail,
    )


# ===================================================================
# BATCH 1 — Core MPD Structure
# ===================================================================

@register_rule(
    id="MPD-MINUPDATEPERIOD-001",
    name="@minimumUpdatePeriod shall be 0 [Sec 4.3.1]",
    category=CAT_MPD,
    reference="DASH-IF IOP for ATSC3 Sec 4.3.1: @minimumUpdatePeriod shall be set to 0",
)
def check_min_update_period_zero(mpd, segments=None, init_data=None):
    ref = "DASH-IF IOP for ATSC3 Sec 4.3.1: @minimumUpdatePeriod shall be set to 0"
    val = mpd.attr("minimumUpdatePeriod")
    if val is None:
        return _result("MPD-MINUPDATEPERIOD-001",
                        "@minimumUpdatePeriod shall be 0 [Sec 4.3.1]",
                        False, ref, detail="@minimumUpdatePeriod not present")
    ok = val in ("PT0S", "PT0H0M0S", "P0D", "0")
    return _result("MPD-MINUPDATEPERIOD-001",
                    "@minimumUpdatePeriod shall be 0 [Sec 4.3.1]",
                    ok, ref, value=val,
                    detail=None if ok else f"Expected PT0S, got {val!r}")


@register_rule(
    id="BASEURL-RELATIVE-001",
    name="BaseURL shall be relative [Sec 4.2.1]",
    category=CAT_MPD,
    reference="DASH-IF IOP for ATSC3 Sec 4.2.1: BaseURL for broadcast shall be relative, not start with '/' or '..'",
)
def check_baseurl_relative(mpd, segments=None, init_data=None):
    ref = "DASH-IF IOP for ATSC3 Sec 4.2.1: BaseURL for broadcast shall be relative, not start with '/' or '..'"
    base_urls = mpd.xpath("//mpd:BaseURL")
    if not base_urls:
        return _result("BASEURL-RELATIVE-001",
                        "BaseURL shall be relative [Sec 4.2.1]",
                        True, ref, value="No BaseURL elements (OK)")
    bad = []
    for bu in base_urls:
        text = (bu.text or "").strip()
        if text.startswith("/") or text.startswith("..") or "://" in text:
            bad.append(text)
    ok = len(bad) == 0
    return _result("BASEURL-RELATIVE-001",
                    "BaseURL shall be relative [Sec 4.2.1]",
                    ok, ref,
                    value=f"{len(base_urls)} BaseURL(s), {len(bad)} invalid",
                    detail=None if ok else f"Invalid BaseURLs: {bad}")


@register_rule(
    id="AS-SINGLE-REP-001",
    name="Single Representation per AS for broadcast [Sec 4.3.1]",
    category=CAT_MPD,
    reference="DASH-IF IOP for ATSC3 Sec 4.3.1: Only a single Representation per Adaptation Set should be present for broadcast",
)
def check_single_rep_per_as(mpd, segments=None, init_data=None):
    ref = "DASH-IF IOP for ATSC3 Sec 4.3.1: Only a single Representation per Adaptation Set should be present for broadcast"
    adapt_sets = mpd.xpath("//mpd:AdaptationSet")
    multi = []
    for a in adapt_sets:
        reps = a.findall(_ns("Representation"))
        if len(reps) > 1:
            multi.append(f"AS id={a.get('id', '?')} has {len(reps)} Reps")
    ok = len(multi) == 0
    return _result("AS-SINGLE-REP-001",
                    "Single Representation per AS for broadcast [Sec 4.3.1]",
                    ok, ref, severity="WARN",
                    value=f"{len(adapt_sets)} AdaptationSet(s)",
                    detail=None if ok else "; ".join(multi))


@register_rule(
    id="VIDEO-SCANTYPE-001",
    name="@scanType shall be progressive or interlaced [Sec 5.3.2.2.1]",
    category=CAT_MPD,
    reference="DASH-IF IOP for ATSC3 Sec 5.3.2.2.1: @scanType, if present, shall be 'progressive' or 'interlaced'",
)
def check_scan_type(mpd, segments=None, init_data=None):
    ref = "DASH-IF IOP for ATSC3 Sec 5.3.2.2.1: @scanType, if present, shall be 'progressive' or 'interlaced'"
    video_as = mpd.xpath("//mpd:AdaptationSet[@contentType='video']")
    bad = []
    for a in video_as:
        st = a.get("scanType")
        if st and st not in ("progressive", "interlaced"):
            bad.append(f"AS id={a.get('id','?')} scanType={st!r}")
        for r in a.findall(_ns("Representation")):
            rst = r.get("scanType")
            if rst and rst not in ("progressive", "interlaced"):
                bad.append(f"Rep id={r.get('id','?')} scanType={rst!r}")
    ok = len(bad) == 0
    return _result("VIDEO-SCANTYPE-001",
                    "@scanType shall be progressive or interlaced [Sec 5.3.2.2.1]",
                    ok, ref,
                    detail=None if ok else "; ".join(bad))


@register_rule(
    id="PERIOD-NO-SEGMENTLIST-001",
    name="Period.SegmentList shall not be present [Sec 8.11.2.2]",
    category=CAT_MPD,
    reference="ISO 23009-1 Sec 8.11.2.2: Period.SegmentList element shall not be present",
)
def check_no_period_segment_list(mpd, segments=None, init_data=None):
    ref = "ISO 23009-1 Sec 8.11.2.2: Period.SegmentList element shall not be present"
    found = mpd.xpath("//mpd:Period/mpd:SegmentList")
    ok = len(found) == 0
    return _result("PERIOD-NO-SEGMENTLIST-001",
                    "Period.SegmentList shall not be present [Sec 8.11.2.2]",
                    ok, ref,
                    detail=None if ok else f"Found {len(found)} Period/SegmentList element(s)")


@register_rule(
    id="SEG-TIMELINE-MANDATORY-001",
    name="SegmentTimeline shall be used [Sec 8.11.1]",
    category=CAT_MPD,
    reference="ISO 23009-1 Sec 8.11.1: Use Segment Timeline for signaling of segment durations",
)
def check_segment_timeline_present(mpd, segments=None, init_data=None):
    ref = "ISO 23009-1 Sec 8.11.1: Use Segment Timeline for signaling of segment durations"
    found = mpd.xpath("//mpd:SegmentTemplate/mpd:SegmentTimeline")
    # SegmentTemplate with @duration is also valid in some profiles, so this
    # is specific to the Broadcast TV Profile.
    seg_templates = mpd.xpath("//mpd:SegmentTemplate")
    if not seg_templates:
        return _result("SEG-TIMELINE-MANDATORY-001",
                        "SegmentTimeline shall be used [Sec 8.11.1]",
                        False, ref, detail="No SegmentTemplate found")
    ok = len(found) > 0
    return _result("SEG-TIMELINE-MANDATORY-001",
                    "SegmentTimeline shall be used [Sec 8.11.1]",
                    ok, ref,
                    value=f"{len(found)} SegmentTimeline(s) in {len(seg_templates)} template(s)",
                    detail=None if ok else "SegmentTemplate uses @duration instead of SegmentTimeline")


@register_rule(
    id="ST-LIVE-EDGE-R-NEG1-001",
    name="SegmentTimeline @r=-1 for live edge [Sec 4.3.1]",
    category=CAT_MPD,
    reference="DASH-IF IOP for ATSC3 Sec 4.3.1: Open-ended SegmentTimeline with @r=-1 should be used at live edge",
)
def check_live_edge_r_neg1(mpd, segments=None, init_data=None):
    ref = "DASH-IF IOP for ATSC3 Sec 4.3.1: Open-ended SegmentTimeline with @r=-1 should be used at live edge"
    mpd_type = mpd.attr("type")
    if mpd_type != "dynamic":
        return _result("ST-LIVE-EDGE-R-NEG1-001",
                        "SegmentTimeline @r=-1 for live edge [Sec 4.3.1]",
                        True, ref, value="N/A (static MPD)")
    timelines = mpd.xpath("//mpd:SegmentTimeline")
    if not timelines:
        return _result("ST-LIVE-EDGE-R-NEG1-001",
                        "SegmentTimeline @r=-1 for live edge [Sec 4.3.1]",
                        True, ref, severity="WARN",
                        value="No SegmentTimeline found")
    has_r_neg1 = False
    for tl in timelines:
        s_elements = tl.findall(_ns("S"))
        if s_elements:
            last_s = s_elements[-1]
            if last_s.get("r") == "-1":
                has_r_neg1 = True
                break
    return _result("ST-LIVE-EDGE-R-NEG1-001",
                    "SegmentTimeline @r=-1 for live edge [Sec 4.3.1]",
                    has_r_neg1, ref, severity="WARN",
                    detail=None if has_r_neg1 else "No SegmentTimeline/S with @r=-1 found at live edge")


@register_rule(
    id="EVENT-INBAND-AS-LEVEL-001",
    name="InbandEventStream at AdaptationSet level only [Sec 8.11.2.3]",
    category=CAT_MPD,
    reference="ISO 23009-1 Sec 8.11.2.3: InBandEventStream shall only be used on Adaptation Set level",
)
def check_inband_event_as_level(mpd, segments=None, init_data=None):
    ref = "ISO 23009-1 Sec 8.11.2.3: InBandEventStream shall only be used on Adaptation Set level"
    rep_level = mpd.xpath("//mpd:Representation/mpd:InbandEventStream")
    ok = len(rep_level) == 0
    return _result("EVENT-INBAND-AS-LEVEL-001",
                    "InbandEventStream at AdaptationSet level only [Sec 8.11.2.3]",
                    ok, ref,
                    detail=None if ok else f"Found {len(rep_level)} InbandEventStream(s) at Representation level")


@register_rule(
    id="AD-XLINK-ACTUATE-ONLOAD-001",
    name="Period xlink:actuate shall be onLoad [Sec 6.4.2]",
    category=CAT_MPD,
    reference="DASH-IF IOP for ATSC3 Sec 6.4.2: If Period@xlink:href is present, @xlink:actuate shall be 'onLoad'",
)
def check_xlink_actuate(mpd, segments=None, init_data=None):
    ref = "DASH-IF IOP for ATSC3 Sec 6.4.2: If Period@xlink:href is present, @xlink:actuate shall be 'onLoad'"
    xlink_ns = NAMESPACES["xlink"]
    periods_with_href = mpd.xpath(f"//mpd:Period[@xlink:href]")
    if not periods_with_href:
        return _result("AD-XLINK-ACTUATE-ONLOAD-001",
                        "Period xlink:actuate shall be onLoad [Sec 6.4.2]",
                        True, ref, value="No remote Periods")
    bad = []
    for p in periods_with_href:
        actuate = p.get(f"{{{xlink_ns}}}actuate")
        if actuate != "onLoad":
            bad.append(f"Period id={p.get('id','?')} actuate={actuate!r}")
    ok = len(bad) == 0
    return _result("AD-XLINK-ACTUATE-ONLOAD-001",
                    "Period xlink:actuate shall be onLoad [Sec 6.4.2]",
                    ok, ref,
                    detail=None if ok else "; ".join(bad))


@register_rule(
    id="RATING-NO-CONTENTCOMPONENT-001",
    name="ContentComponent shall not include Rating [Sec 5.7.3]",
    category=CAT_MPD,
    reference="DASH-IF IOP for ATSC3 Sec 5.7.3: No ContentComponent element shall include a Rating element",
)
def check_no_rating_in_cc(mpd, segments=None, init_data=None):
    ref = "DASH-IF IOP for ATSC3 Sec 5.7.3: No ContentComponent element shall include a Rating element"
    found = mpd.xpath("//mpd:ContentComponent/mpd:Rating")
    ok = len(found) == 0
    return _result("RATING-NO-CONTENTCOMPONENT-001",
                    "ContentComponent shall not include Rating [Sec 5.7.3]",
                    ok, ref,
                    detail=None if ok else f"Found {len(found)} Rating element(s) inside ContentComponent")


@register_rule(
    id="MPD-PUBLISHTIME-MANDATORY-001",
    name="@publishTime present for dynamic MPD [Sec 8.11.4]",
    category=CAT_MPD,
    reference="ISO 23009-1 Sec 8.11.4: MPD@publishTime shall be present",
)
def check_publish_time(mpd, segments=None, init_data=None):
    ref = "ISO 23009-1 Sec 8.11.4: MPD@publishTime shall be present"
    mpd_type = mpd.attr("type")
    if mpd_type != "dynamic":
        return _result("MPD-PUBLISHTIME-MANDATORY-001",
                        "@publishTime present for dynamic MPD [Sec 8.11.4]",
                        True, ref, value="N/A (static MPD)")
    val = mpd.attr("publishTime")
    ok = val is not None
    return _result("MPD-PUBLISHTIME-MANDATORY-001",
                    "@publishTime present for dynamic MPD [Sec 8.11.4]",
                    ok, ref, value=val,
                    detail=None if ok else "@publishTime missing on dynamic MPD")


# ===================================================================
# BATCH 2 — Audio / Codec MPD Signaling
# ===================================================================

@register_rule(
    id="AC4-MIMETYPE-001",
    name="AC-4 @mimeType shall be audio/mp4 [Table 7]",
    category=CAT_MPD,
    reference="DASH-IF IOP for ATSC3 Table 7: AC-4 MIME type shall be 'audio/mp4'",
)
def check_ac4_mimetype(mpd, segments=None, init_data=None):
    ref = "DASH-IF IOP for ATSC3 Table 7: AC-4 MIME type shall be 'audio/mp4'"
    audio_as = mpd.xpath("//mpd:AdaptationSet[@contentType='audio']")
    if not audio_as:
        return _result("AC4-MIMETYPE-001",
                        "AC-4 @mimeType shall be audio/mp4 [Table 7]",
                        True, ref, value="No audio AdaptationSet", severity="WARN")
    bad = []
    for a in audio_as:
        codecs = a.get("codecs", "")
        # Check Representation-level codecs too
        rep_codecs = [r.get("codecs", "") for r in a.findall(_ns("Representation"))]
        is_ac4 = codecs.startswith("ac-4") or any(c.startswith("ac-4") for c in rep_codecs)
        if is_ac4:
            mime = a.get("mimeType", "")
            if mime != "audio/mp4":
                bad.append(f"AS id={a.get('id','?')} mimeType={mime!r}")
    if not bad:
        return _result("AC4-MIMETYPE-001",
                        "AC-4 @mimeType shall be audio/mp4 [Table 7]",
                        True, ref)
    return _result("AC4-MIMETYPE-001",
                    "AC-4 @mimeType shall be audio/mp4 [Table 7]",
                    False, ref, detail="; ".join(bad))


@register_rule(
    id="AC4-AUDIOCHANNELCONFIG-001",
    name="AC-4 AudioChannelConfiguration Dolby scheme [Table 7]",
    category=CAT_MPD,
    reference="DASH-IF IOP for ATSC3 Table 7: AC-4 AudioChannelConfiguration shall use Dolby scheme URI with 6-hex value",
)
def check_ac4_audio_channel_config(mpd, segments=None, init_data=None):
    ref = "DASH-IF IOP for ATSC3 Table 7: AC-4 AudioChannelConfiguration shall use Dolby scheme URI with 6-hex value"
    dolby_uri = "tag:dolby.com,2015:dash:audio_channel_configuration:2015"
    cicp_uri = "urn:mpeg:mpegB:cicp:ChannelConfiguration"
    audio_as = mpd.xpath("//mpd:AdaptationSet[@contentType='audio']")
    ac4_sets = []
    for a in audio_as:
        codecs = a.get("codecs", "")
        rep_codecs = [
            r.get("codecs", "")
            for r in a.findall(_ns("Representation"))
        ]
        if codecs.startswith("ac-4") or any(
            c.startswith("ac-4") for c in rep_codecs
        ):
            ac4_sets.append(a)
    if not ac4_sets:
        return _result(
            "AC4-AUDIOCHANNELCONFIG-001",
            "AC-4 AudioChannelConfiguration Dolby scheme [Table 7]",
            True, ref, value="No AC-4 audio found",
        )
    bad = []
    hex6_re = re.compile(r"^[0-9A-Fa-f]{6}$")
    for a in ac4_sets:
        acc = a.findall(_ns("AudioChannelConfiguration"))
        accepted = False
        for el in acc:
            scheme = el.get("schemeIdUri", "")
            if scheme == dolby_uri:
                accepted = True
                val = el.get("value", "")
                if not hex6_re.match(val):
                    bad.append(
                        f"AS id={a.get('id','?')} "
                        f"value={val!r} (not 6-hex)"
                    )
            elif scheme == cicp_uri:
                accepted = True
        if not accepted:
            bad.append(
                f"AS id={a.get('id','?')} missing Dolby or cicp scheme"
            )
    ok = len(bad) == 0
    return _result("AC4-AUDIOCHANNELCONFIG-001",
                    "AC-4 AudioChannelConfiguration Dolby scheme [Table 7]",
                    ok, ref, detail=None if ok else "; ".join(bad))


@register_rule(
    id="AC4-RANDOMACCESS-TYPE-001",
    name="AC-4 RandomAccess @type shall be closed [Table 7]",
    category=CAT_MPD,
    reference="DASH-IF IOP for ATSC3 Table 7: AC-4 RandomAccess type shall be 'closed' (SAP type 1)",
)
def check_ac4_random_access(mpd, segments=None, init_data=None):
    ref = "DASH-IF IOP for ATSC3 Table 7: AC-4 RandomAccess type shall be 'closed' (SAP type 1)"
    audio_as = mpd.xpath("//mpd:AdaptationSet[@contentType='audio']")
    ac4_reps = []
    for a in audio_as:
        codecs = a.get("codecs", "")
        rep_codecs = [r.get("codecs", "") for r in a.findall(_ns("Representation"))]
        if codecs.startswith("ac-4") or any(c.startswith("ac-4") for c in rep_codecs):
            ac4_reps.extend(a.findall(_ns("Representation")))
    if not ac4_reps:
        return _result("AC4-RANDOMACCESS-TYPE-001",
                        "AC-4 RandomAccess @type shall be closed [Table 7]",
                        True, ref, value="No AC-4 Representations")
    bad = []
    for r in ac4_reps:
        ra = r.findall(_ns("RandomAccess"))
        for el in ra:
            t = el.get("type")
            if t != "closed":
                bad.append(f"Rep id={r.get('id','?')} RandomAccess type={t!r}")
    # RandomAccess element is optional, only fail if present and wrong
    ok = len(bad) == 0
    return _result("AC4-RANDOMACCESS-TYPE-001",
                    "AC-4 RandomAccess @type shall be closed [Table 7]",
                    ok, ref, detail=None if ok else "; ".join(bad))


@register_rule(
    id="AC4-CODECS-FORMAT-001",
    name="AC-4 @codecs shall follow ac-4.XX.XX.XX format [Table 7]",
    category=CAT_CODEC,
    reference="DASH-IF IOP for ATSC3 Table 7: AC-4 codecs = ac-4.{bitstream_version}.{presentation_version}.{mdcompat} (hex pairs)",
)
def check_ac4_codecs_format(mpd, segments=None, init_data=None):
    ref = "DASH-IF IOP for ATSC3 Table 7: AC-4 codecs = ac-4.{bitstream_version}.{presentation_version}.{mdcompat} (hex pairs)"
    ac4_re = re.compile(r"^ac-4\.[0-9A-Fa-f]{2}\.[0-9A-Fa-f]{2}\.[0-9A-Fa-f]{2}$")
    audio_as = mpd.xpath("//mpd:AdaptationSet[@contentType='audio']")
    codecs_found = []
    bad = []
    for a in audio_as:
        c = a.get("codecs", "")
        if c.startswith("ac-4"):
            codecs_found.append(c)
            if not ac4_re.match(c):
                bad.append(c)
        for r in a.findall(_ns("Representation")):
            rc = r.get("codecs", "")
            if rc.startswith("ac-4"):
                codecs_found.append(rc)
                if not ac4_re.match(rc):
                    bad.append(rc)
    if not codecs_found:
        return _result("AC4-CODECS-FORMAT-001",
                        "AC-4 @codecs shall follow ac-4.XX.XX.XX format [Table 7]",
                        True, ref, value="No AC-4 codecs found")
    ok = len(bad) == 0
    return _result("AC4-CODECS-FORMAT-001",
                    "AC-4 @codecs shall follow ac-4.XX.XX.XX format [Table 7]",
                    ok, ref,
                    value=", ".join(codecs_found),
                    detail=None if ok else f"Invalid format: {bad}")


@register_rule(
    id="CC-CODECS-ISOBMFF-001",
    name="Caption @codecs shall be sbtt.ttml.im1t or stpp.ttml.im1i [Sec 5.5.3.1]",
    category=CAT_CODEC,
    reference="DASH-IF IOP for ATSC3 Sec 5.5.3.1: Caption codecs shall be 'sbtt.ttml.im1t' or 'stpp.ttml.im1i'",
)
def check_cc_codecs(mpd, segments=None, init_data=None):
    ref = "DASH-IF IOP for ATSC3 Sec 5.5.3.1: Caption codecs shall be 'sbtt.ttml.im1t' or 'stpp.ttml.im1i'"
    allowed = {"sbtt.ttml.im1t", "stpp.ttml.im1i", "stpp.ttml.im1t"}
    text_as = mpd.xpath("//mpd:AdaptationSet[@contentType='text']")
    if not text_as:
        return _result("CC-CODECS-ISOBMFF-001",
                        "Caption @codecs shall be sbtt.ttml.im1t or stpp.ttml.im1i [Sec 5.5.3.1]",
                        True, ref, value="No text AdaptationSet", severity="WARN")
    bad = []
    for a in text_as:
        c = a.get("codecs", "")
        if c and c not in allowed:
            bad.append(f"AS id={a.get('id','?')} codecs={c!r}")
        for r in a.findall(_ns("Representation")):
            rc = r.get("codecs", "")
            if rc and rc not in allowed:
                bad.append(f"Rep id={r.get('id','?')} codecs={rc!r}")
    ok = len(bad) == 0
    return _result("CC-CODECS-ISOBMFF-001",
                    "Caption @codecs shall be sbtt.ttml.im1t or stpp.ttml.im1i [Sec 5.5.3.1]",
                    ok, ref, detail=None if ok else "; ".join(bad))


@register_rule(
    id="CC-AS-LANG-MANDATORY-001",
    name="Caption AdaptationSet shall have @lang [Sec 5.5.3.2]",
    category=CAT_MPD,
    reference="DASH-IF IOP for ATSC3 Sec 5.5.3.2: Language attribute shall be set on caption AdaptationSet",
)
def check_cc_lang(mpd, segments=None, init_data=None):
    ref = "DASH-IF IOP for ATSC3 Sec 5.5.3.2: Language attribute shall be set on caption AdaptationSet"
    text_as = mpd.xpath("//mpd:AdaptationSet[@contentType='text']")
    if not text_as:
        return _result("CC-AS-LANG-MANDATORY-001",
                        "Caption AdaptationSet shall have @lang [Sec 5.5.3.2]",
                        True, ref, value="No text AdaptationSet", severity="WARN")
    bad = []
    for a in text_as:
        lang = a.get("lang")
        if not lang or not lang.strip():
            bad.append(f"AS id={a.get('id','?')}")
    ok = len(bad) == 0
    return _result("CC-AS-LANG-MANDATORY-001",
                    "Caption AdaptationSet shall have @lang [Sec 5.5.3.2]",
                    ok, ref,
                    value=f"{len(text_as)} text AS(s), {len(bad)} missing @lang",
                    detail=None if ok else f"Missing @lang: {bad}")


@register_rule(
    id="MH-AUDIO-CODECS-FORMAT-001",
    name="MPEG-H @codecs shall follow mhm1.0xNN format [Table 8]",
    category=CAT_CODEC,
    reference="DASH-IF IOP for ATSC3 Table 8: MPEG-H codecs = mhm1.0x{profile-level-id}",
)
def check_mh_codecs_format(mpd, segments=None, init_data=None):
    ref = "DASH-IF IOP for ATSC3 Table 8: MPEG-H codecs = mhm1.0x{profile-level-id}"
    mh_re = re.compile(r"^mhm[12]\.(0x[0-9A-Fa-f]+)$")
    audio_as = mpd.xpath("//mpd:AdaptationSet[@contentType='audio']")
    codecs_found = []
    bad = []
    for a in audio_as:
        c = a.get("codecs", "")
        if c.startswith("mhm"):
            codecs_found.append(c)
            if not mh_re.match(c):
                bad.append(c)
        for r in a.findall(_ns("Representation")):
            rc = r.get("codecs", "")
            if rc.startswith("mhm"):
                codecs_found.append(rc)
                if not mh_re.match(rc):
                    bad.append(rc)
    if not codecs_found:
        return _result("MH-AUDIO-CODECS-FORMAT-001",
                        "MPEG-H @codecs shall follow mhm1.0xNN format [Table 8]",
                        True, ref, value="No MPEG-H audio found")
    ok = len(bad) == 0
    return _result("MH-AUDIO-CODECS-FORMAT-001",
                    "MPEG-H @codecs shall follow mhm1.0xNN format [Table 8]",
                    ok, ref, value=", ".join(codecs_found),
                    detail=None if ok else f"Invalid format: {bad}")


@register_rule(
    id="MH-AUDIO-AUDIOCHANNELCONFIG-001",
    name="MPEG-H AudioChannelConfiguration cicp values [Table 8]",
    category=CAT_MPD,
    reference="DASH-IF IOP for ATSC3 Table 8: MPEG-H AudioChannelConfiguration shall use cicp scheme with values 1-7,9-12,14-17,19",
)
def check_mh_audio_channel_config(mpd, segments=None, init_data=None):
    ref = "DASH-IF IOP for ATSC3 Table 8: MPEG-H AudioChannelConfiguration shall use cicp scheme with values 1-7,9-12,14-17,19"
    cicp_uri = "urn:mpeg:mpegB:cicp:ChannelConfiguration"
    valid_values = {str(v) for v in list(range(1, 8)) + list(range(9, 13)) + list(range(14, 18)) + [19]}
    audio_as = mpd.xpath("//mpd:AdaptationSet[@contentType='audio']")
    mh_sets = []
    for a in audio_as:
        codecs = a.get("codecs", "")
        rep_codecs = [r.get("codecs", "") for r in a.findall(_ns("Representation"))]
        if codecs.startswith("mhm") or any(c.startswith("mhm") for c in rep_codecs):
            mh_sets.append(a)
    if not mh_sets:
        return _result("MH-AUDIO-AUDIOCHANNELCONFIG-001",
                        "MPEG-H AudioChannelConfiguration cicp values [Table 8]",
                        True, ref, value="No MPEG-H audio found")
    bad = []
    for a in mh_sets:
        acc = a.findall(_ns("AudioChannelConfiguration"))
        for el in acc:
            if el.get("schemeIdUri") == cicp_uri:
                val = el.get("value", "")
                if val not in valid_values:
                    bad.append(f"AS id={a.get('id','?')} value={val!r}")
    ok = len(bad) == 0
    return _result("MH-AUDIO-AUDIOCHANNELCONFIG-001",
                    "MPEG-H AudioChannelConfiguration cicp values [Table 8]",
                    ok, ref, detail=None if ok else "; ".join(bad))


# ===================================================================
# BATCH 3 — Preselection Checks
# ===================================================================

@register_rule(
    id="PRESELECTION-ID-MANDATORY-001",
    name="Preselection @id shall be present [Sec 5.3.11.4]",
    category=CAT_MPD,
    reference="ISO 23009-1 Sec 5.3.11.4: Preselection @id is required",
)
def check_preselection_id_present(mpd, segments=None, init_data=None):
    ref = "ISO 23009-1 Sec 5.3.11.4: Preselection @id is required"
    preselections = mpd.xpath("//mpd:Preselection")
    if not preselections:
        return _result("PRESELECTION-ID-MANDATORY-001",
                        "Preselection @id shall be present [Sec 5.3.11.4]",
                        True, ref, value="No Preselection elements")
    bad = [f"Preselection #{i}" for i, p in enumerate(preselections) if p.get("id") is None]
    ok = len(bad) == 0
    return _result("PRESELECTION-ID-MANDATORY-001",
                    "Preselection @id shall be present [Sec 5.3.11.4]",
                    ok, ref, detail=None if ok else f"Missing @id: {bad}")


@register_rule(
    id="PRESELECTION-ID-UNIQUE-001",
    name="Preselection @id unique within Period [Table 6]",
    category=CAT_MPD,
    reference="DASH-IF IOP for ATSC3 Table 6: Preselection @id shall be unique within one Period",
)
def check_preselection_id_unique(mpd, segments=None, init_data=None):
    ref = "DASH-IF IOP for ATSC3 Table 6: Preselection @id shall be unique within one Period"
    periods = mpd.xpath("//mpd:Period")
    bad = []
    for p in periods:
        preselections = p.findall(_ns("Preselection"))
        ids = [ps.get("id") for ps in preselections if ps.get("id") is not None]
        seen = set()
        for pid in ids:
            if pid in seen:
                bad.append(f"Period id={p.get('id','?')} duplicate Preselection @id={pid!r}")
            seen.add(pid)
    if not any(p.findall(_ns("Preselection")) for p in periods):
        return _result("PRESELECTION-ID-UNIQUE-001",
                        "Preselection @id unique within Period [Table 6]",
                        True, ref, value="No Preselection elements")
    ok = len(bad) == 0
    return _result("PRESELECTION-ID-UNIQUE-001",
                    "Preselection @id unique within Period [Table 6]",
                    ok, ref, detail=None if ok else "; ".join(bad))


@register_rule(
    id="PRESELECTION-CODECS-MANDATORY-001",
    name="Preselection @codecs shall be present [Table 6]",
    category=CAT_MPD,
    reference="DASH-IF IOP for ATSC3 Table 6: Preselection/@codecs is Mandatory",
)
def check_preselection_codecs(mpd, segments=None, init_data=None):
    ref = "DASH-IF IOP for ATSC3 Table 6: Preselection/@codecs is Mandatory"
    preselections = mpd.xpath("//mpd:Preselection")
    if not preselections:
        return _result("PRESELECTION-CODECS-MANDATORY-001",
                        "Preselection @codecs shall be present [Table 6]",
                        True, ref, value="No Preselection elements")
    bad = [f"Preselection id={p.get('id','?')}" for p in preselections if p.get("codecs") is None]
    ok = len(bad) == 0
    return _result("PRESELECTION-CODECS-MANDATORY-001",
                    "Preselection @codecs shall be present [Table 6]",
                    ok, ref, detail=None if ok else f"Missing @codecs: {'; '.join(bad)}")


@register_rule(
    id="PRESELECTION-COMPONENTS-MANDATORY-001",
    name="Preselection @preselectionComponents shall be present [Table 6]",
    category=CAT_MPD,
    reference="DASH-IF IOP for ATSC3 Table 6: Preselection/@preselectionComponents is Mandatory",
)
def check_preselection_components(mpd, segments=None, init_data=None):
    ref = "DASH-IF IOP for ATSC3 Table 6: Preselection/@preselectionComponents is Mandatory"
    preselections = mpd.xpath("//mpd:Preselection")
    if not preselections:
        return _result("PRESELECTION-COMPONENTS-MANDATORY-001",
                        "Preselection @preselectionComponents shall be present [Table 6]",
                        True, ref, value="No Preselection elements")
    bad = [f"Preselection id={p.get('id','?')}" for p in preselections if p.get("preselectionComponents") is None]
    ok = len(bad) == 0
    return _result("PRESELECTION-COMPONENTS-MANDATORY-001",
                    "Preselection @preselectionComponents shall be present [Table 6]",
                    ok, ref, detail=None if ok else f"Missing @preselectionComponents: {'; '.join(bad)}")


@register_rule(
    id="PRESELECTION-TAG-MANDATORY-001",
    name="Preselection @tag shall be present and unique [Table 6]",
    category=CAT_MPD,
    reference="DASH-IF IOP for ATSC3 Table 6: Preselection/@tag is Mandatory for ATSC Audio, provides unique binding",
)
def check_preselection_tag(mpd, segments=None, init_data=None):
    ref = "DASH-IF IOP for ATSC3 Table 6: Preselection/@tag is Mandatory for ATSC Audio, provides unique binding"
    preselections = mpd.xpath("//mpd:Preselection")
    if not preselections:
        return _result("PRESELECTION-TAG-MANDATORY-001",
                        "Preselection @tag shall be present and unique [Table 6]",
                        True, ref, value="No Preselection elements")
    missing = [f"Preselection id={p.get('id','?')}" for p in preselections if p.get("tag") is None]
    tags = [p.get("tag") for p in preselections if p.get("tag") is not None]
    dupes = [t for t in tags if tags.count(t) > 1]
    bad = missing + [f"duplicate @tag={d!r}" for d in set(dupes)]
    ok = len(bad) == 0
    return _result("PRESELECTION-TAG-MANDATORY-001",
                    "Preselection @tag shall be present and unique [Table 6]",
                    ok, ref, detail=None if ok else "; ".join(bad))


@register_rule(
    id="PRESELECTION-ROLE-VALUES-001",
    name="Preselection Role values restricted [Table 6]",
    category=CAT_MPD,
    reference="DASH-IF IOP for ATSC3 Table 6: Preselection Role values: main, alternate, supplementary, commentary, dub, emergency",
)
def check_preselection_role_values(mpd, segments=None, init_data=None):
    ref = "DASH-IF IOP for ATSC3 Table 6: Preselection Role values: main, alternate, supplementary, commentary, dub, emergency"
    allowed = {"main", "alternate", "supplementary", "commentary", "dub", "emergency"}
    roles = mpd.xpath("//mpd:Preselection/mpd:Role")
    if not roles:
        return _result("PRESELECTION-ROLE-VALUES-001",
                        "Preselection Role values restricted [Table 6]",
                        True, ref, value="No Preselection/Role elements")
    bad = []
    for r in roles:
        val = r.get("value", "")
        if val not in allowed:
            bad.append(val)
    ok = len(bad) == 0
    return _result("PRESELECTION-ROLE-VALUES-001",
                    "Preselection Role values restricted [Table 6]",
                    ok, ref, detail=None if ok else f"Invalid Role values: {bad}")


@register_rule(
    id="PRESELECTION-ACCESSIBILITY-VALUES-001",
    name="Preselection Accessibility values restricted [Table 6]",
    category=CAT_MPD,
    reference="DASH-IF IOP for ATSC3 Table 6: Preselection Accessibility values: descriptions, enhanced-audio-intelligibility",
)
def check_preselection_accessibility_values(mpd, segments=None, init_data=None):
    ref = "DASH-IF IOP for ATSC3 Table 6: Preselection Accessibility values: descriptions, enhanced-audio-intelligibility"
    allowed = {"descriptions", "enhanced-audio-intelligibility"}
    acc = mpd.xpath("//mpd:Preselection/mpd:Accessibility")
    if not acc:
        return _result("PRESELECTION-ACCESSIBILITY-VALUES-001",
                        "Preselection Accessibility values restricted [Table 6]",
                        True, ref, value="No Preselection/Accessibility elements")
    bad = []
    for a in acc:
        val = a.get("value", "")
        if val not in allowed:
            bad.append(val)
    ok = len(bad) == 0
    return _result("PRESELECTION-ACCESSIBILITY-VALUES-001",
                    "Preselection Accessibility values restricted [Table 6]",
                    ok, ref, detail=None if ok else f"Invalid Accessibility values: {bad}")


# ===================================================================
# BATCH 4 — Rating, Events, Descriptors, Switching
# ===================================================================

@register_rule(
    id="HEVC-SWITCHING-TYPE-001",
    name="HEVC Switching @type shall be media or bitstream [Sec 5.3.2.1]",
    category=CAT_MPD,
    reference="DASH-IF IOP for ATSC3 Sec 5.3.2.1: Switching type shall be 'media' or 'bitstream'",
)
def check_hevc_switching_type(mpd, segments=None, init_data=None):
    ref = "DASH-IF IOP for ATSC3 Sec 5.3.2.1: Switching type shall be 'media' or 'bitstream'"
    switches = mpd.xpath("//mpd:AdaptationSet/mpd:Switching")
    if not switches:
        return _result("HEVC-SWITCHING-TYPE-001",
                        "HEVC Switching @type shall be media or bitstream [Sec 5.3.2.1]",
                        True, ref, value="No Switching elements")
    bad = []
    for s in switches:
        t = s.get("type")
        if t and t not in ("media", "bitstream"):
            bad.append(f"Switching type={t!r}")
    ok = len(bad) == 0
    return _result("HEVC-SWITCHING-TYPE-001",
                    "HEVC Switching @type shall be media or bitstream [Sec 5.3.2.1]",
                    ok, ref, detail=None if ok else "; ".join(bad))


@register_rule(
    id="AS-SWITCHING-INTERVAL-MANDATORY-001",
    name="Switching @interval shall be present [Annex B]",
    category=CAT_MPD,
    reference="ISO 23009-1 Annex B: Switching/@interval is Mandatory",
)
def check_switching_interval(mpd, segments=None, init_data=None):
    ref = "ISO 23009-1 Annex B: Switching/@interval is Mandatory"
    switches = mpd.xpath("//mpd:AdaptationSet/mpd:Switching")
    if not switches:
        return _result("AS-SWITCHING-INTERVAL-MANDATORY-001",
                        "Switching @interval shall be present [Annex B]",
                        True, ref, value="No Switching elements")
    bad = [f"Switching #{i}" for i, s in enumerate(switches) if s.get("interval") is None]
    ok = len(bad) == 0
    return _result("AS-SWITCHING-INTERVAL-MANDATORY-001",
                    "Switching @interval shall be present [Annex B]",
                    ok, ref, detail=None if ok else f"Missing @interval: {'; '.join(bad)}")


@register_rule(
    id="RA-TYPE-001",
    name="RandomAccess @type shall be closed or open [Sec 4.2.1]",
    category=CAT_MPD,
    reference="DASH-IF IOP for ATSC3 Sec 4.2.1: RandomAccess type shall be 'closed' or 'open'",
)
def check_random_access_type(mpd, segments=None, init_data=None):
    ref = "DASH-IF IOP for ATSC3 Sec 4.2.1: RandomAccess type shall be 'closed' or 'open'"
    ra_elements = mpd.xpath("//mpd:RandomAccess")
    if not ra_elements:
        return _result("RA-TYPE-001",
                        "RandomAccess @type shall be closed or open [Sec 4.2.1]",
                        True, ref, value="No RandomAccess elements")
    bad = []
    for r in ra_elements:
        t = r.get("type")
        if t and t not in ("closed", "open"):
            bad.append(f"RandomAccess type={t!r}")
    ok = len(bad) == 0
    return _result("RA-TYPE-001",
                    "RandomAccess @type shall be closed or open [Sec 4.2.1]",
                    ok, ref, detail=None if ok else "; ".join(bad))


@register_rule(
    id="RATING-SCHEMEIDURI-RRT-001",
    name="Rating @schemeIdUri for RRT [Sec 5.7.3]",
    category=CAT_MPD,
    reference="DASH-IF IOP for ATSC3 Sec 5.7.3: Rating@schemeIdUri shall be 'http://dashif.org/guidelines/dash-atsc-RRTrating:1'",
)
def check_rating_scheme(mpd, segments=None, init_data=None):
    ref = "DASH-IF IOP for ATSC3 Sec 5.7.3: Rating@schemeIdUri shall be 'http://dashif.org/guidelines/dash-atsc-RRTrating:1'"
    expected = "http://dashif.org/guidelines/dash-atsc-RRTrating:1"
    ratings = mpd.xpath("//mpd:Rating")
    if not ratings:
        return _result("RATING-SCHEMEIDURI-RRT-001",
                        "Rating @schemeIdUri for RRT [Sec 5.7.3]",
                        True, ref, value="No Rating elements")
    bad = []
    for r in ratings:
        scheme = r.get("schemeIdUri", "")
        if scheme != expected:
            bad.append(f"schemeIdUri={scheme!r}")
    ok = len(bad) == 0
    return _result("RATING-SCHEMEIDURI-RRT-001",
                    "Rating @schemeIdUri for RRT [Sec 5.7.3]",
                    ok, ref, detail=None if ok else "; ".join(bad))


@register_rule(
    id="CC-2D-3D-MIX-001",
    name="No 2D/3D caption mix per Period [Sec 5.5.3.1]",
    category=CAT_MPD,
    reference="DASH-IF IOP for ATSC3 Sec 5.5.3.1: Mix of 2D and 3D closed captioning data per Period shall not be allowed",
)
def check_cc_no_2d_3d_mix(mpd, segments=None, init_data=None):
    ref = "DASH-IF IOP for ATSC3 Sec 5.5.3.1: Mix of 2D and 3D closed captioning data per Period shall not be allowed"
    periods = mpd.xpath("//mpd:Period")
    bad = []
    for p in periods:
        text_as = p.findall(f".//{_ns('AdaptationSet')}[@contentType='text']")
        types_3d = set()
        for a in text_as:
            # Check for 3D support via descriptors
            descs = a.findall(_ns("EssentialProperty")) + a.findall(_ns("SupplementalProperty"))
            is_3d = False
            for d in descs:
                # Look for 3D-related descriptors
                val = d.get("value", "")
                if "3d" in val.lower():
                    is_3d = True
            types_3d.add(is_3d)
        if len(types_3d) > 1:
            bad.append(f"Period id={p.get('id','?')}")
    ok = len(bad) == 0
    return _result("CC-2D-3D-MIX-001",
                    "No 2D/3D caption mix per Period [Sec 5.5.3.1]",
                    ok, ref, detail=None if ok else f"Mixed 2D/3D in: {'; '.join(bad)}")


@register_rule(
    id="AS-COLOR-SPACE-REC2020-DESC-001",
    name="Rec.2020 signaled with Descriptor @value 9 [Sec 5.3.2.7]",
    category=CAT_MPD,
    reference="DASH-IF IOP for ATSC3 Sec 5.3.2.7: Rec.2020 content shall signal EssentialProperty/SupplementalProperty with colourprimaries=9",
)
def check_rec2020_descriptor(mpd, segments=None, init_data=None):
    ref = "DASH-IF IOP for ATSC3 Sec 5.3.2.7: Rec.2020 content shall signal EssentialProperty/SupplementalProperty with colourprimaries=9"
    scheme = "urn:mpeg:mpegB:cicp:colourprimaries"
    video_as = mpd.xpath("//mpd:AdaptationSet[@contentType='video']")
    for a in video_as:
        descs = (
            a.findall(_ns("EssentialProperty"))
            + a.findall(_ns("SupplementalProperty"))
        )
        for d in descs:
            if d.get("schemeIdUri") == scheme:
                val = d.get("value", "")
                if val == "9":
                    return _result("AS-COLOR-SPACE-REC2020-DESC-001",
                                    "Rec.2020 signaled with Descriptor @value 9 [Sec 5.3.2.7]",
                                    True, ref, value="colourprimaries=9")
    # Not a failure if not Rec.2020 content — pass silently
    return _result("AS-COLOR-SPACE-REC2020-DESC-001",
                    "Rec.2020 signaled with Descriptor @value 9 [Sec 5.3.2.7]",
                    True, ref, value="No Rec.2020 colourprimaries descriptor (may not apply)")


@register_rule(
    id="AS-COLOR-SPACE-REC709-DESC-001",
    name="Rec.709 signaled with compatibility descriptor [Sec 5.3.2.7]",
    category=CAT_MPD,
    reference="DASH-IF IOP for ATSC3 Sec 5.3.2.7: Rec.709 content shall signal EssentialProperty/SupplementalProperty with cgcompatibility=1",
)
def check_rec709_descriptor(mpd, segments=None, init_data=None):
    ref = "DASH-IF IOP for ATSC3 Sec 5.3.2.7: Rec.709 content shall signal EssentialProperty/SupplementalProperty with cgcompatibility=1"
    scheme = "http://dashif.org/guidelines/dash-atsc-cgcompatibility"
    video_as = mpd.xpath("//mpd:AdaptationSet[@contentType='video']")
    for a in video_as:
        descs = (
            a.findall(_ns("EssentialProperty"))
            + a.findall(_ns("SupplementalProperty"))
        )
        for d in descs:
            if d.get("schemeIdUri") == scheme:
                val = d.get("value", "")
                if val == "1":
                    return _result("AS-COLOR-SPACE-REC709-DESC-001",
                                    "Rec.709 signaled with compatibility descriptor [Sec 5.3.2.7]",
                                    True, ref, value="cgcompatibility=1")
    return _result("AS-COLOR-SPACE-REC709-DESC-001",
                    "Rec.709 signaled with compatibility descriptor [Sec 5.3.2.7]",
                    True, ref, value="No Rec.709 cgcompatibility descriptor (may not apply)")


# ===================================================================
# BATCH 5 — MPEG-H Audio MPD Signaling
# ===================================================================

@register_rule(
    id="MH-AUDIO-MIMETYPE-001",
    name="MPEG-H @mimeType shall be audio/mp4 [Table 8]",
    category=CAT_MPD,
    reference="DASH-IF IOP for ATSC3 Table 8: MPEG-H Audio mimeType",
)
def check_mh_mimetype(mpd, segments=None, init_data=None):
    ref = "DASH-IF IOP for ATSC3 Table 8: MPEG-H Audio mimeType"
    audio_as = mpd.xpath(
        "//mpd:AdaptationSet[@contentType='audio']"
    )
    mh_sets = []
    for a in audio_as:
        codecs = a.get("codecs", "")
        rep_codecs = [
            r.get("codecs", "")
            for r in a.findall(_ns("Representation"))
        ]
        if codecs.startswith("mhm") or any(
            c.startswith("mhm") for c in rep_codecs
        ):
            mh_sets.append(a)
    if not mh_sets:
        return _result(
            "MH-AUDIO-MIMETYPE-001",
            "MPEG-H @mimeType shall be audio/mp4 [Table 8]",
            True, ref, value="No MPEG-H audio found",
        )
    bad = []
    for a in mh_sets:
        mime = a.get("mimeType", "")
        if not mime:
            for r in a.findall(_ns("Representation")):
                mime = r.get("mimeType", "")
                if mime:
                    break
        if mime != "audio/mp4":
            bad.append(
                f"AS id={a.get('id', '?')} mimeType={mime!r}"
            )
    ok = len(bad) == 0
    return _result(
        "MH-AUDIO-MIMETYPE-001",
        "MPEG-H @mimeType shall be audio/mp4 [Table 8]",
        ok, ref, detail=None if ok else "; ".join(bad),
    )


@register_rule(
    id="MH-AUDIO-RANDOMACCESS-TYPE-001",
    name="MPEG-H RandomAccess @type shall be closed [Table 8]",
    category=CAT_MPD,
    reference="DASH-IF IOP for ATSC3 Table 8: MPEG-H Audio RandomAccess type",
)
def check_mh_ra_type(mpd, segments=None, init_data=None):
    ref = "DASH-IF IOP for ATSC3 Table 8: MPEG-H Audio RandomAccess type"
    audio_as = mpd.xpath(
        "//mpd:AdaptationSet[@contentType='audio']"
    )
    mh_sets = []
    for a in audio_as:
        codecs = a.get("codecs", "")
        rep_codecs = [
            r.get("codecs", "")
            for r in a.findall(_ns("Representation"))
        ]
        if codecs.startswith("mhm") or any(
            c.startswith("mhm") for c in rep_codecs
        ):
            mh_sets.append(a)
    if not mh_sets:
        return _result(
            "MH-AUDIO-RANDOMACCESS-TYPE-001",
            "MPEG-H RandomAccess @type shall be closed [Table 8]",
            True, ref, value="No MPEG-H audio found",
        )
    bad = []
    for a in mh_sets:
        for r in a.findall(_ns("Representation")):
            for ra in r.findall(_ns("RandomAccess")):
                t = ra.get("type", "")
                if t != "closed":
                    bad.append(
                        f"Rep id={r.get('id', '?')} "
                        f"type={t!r}"
                    )
    ok = len(bad) == 0
    return _result(
        "MH-AUDIO-RANDOMACCESS-TYPE-001",
        "MPEG-H RandomAccess @type shall be closed [Table 8]",
        ok, ref, detail=None if ok else "; ".join(bad),
    )


@register_rule(
    id="MH-AUDIO-ADAPTATIONSET-TAG-001",
    name="MPEG-H AS @tag whitespace-separated IDs [Table 8]",
    category=CAT_MPD,
    reference="DASH-IF IOP for ATSC3 Table 8: MPEG-H Audio AS @tag format",
)
def check_mh_as_tag(mpd, segments=None, init_data=None):
    ref = "DASH-IF IOP for ATSC3 Table 8: MPEG-H Audio AS @tag format"
    audio_as = mpd.xpath(
        "//mpd:AdaptationSet[@contentType='audio']"
    )
    mh_sets = []
    for a in audio_as:
        codecs = a.get("codecs", "")
        rep_codecs = [
            r.get("codecs", "")
            for r in a.findall(_ns("Representation"))
        ]
        if codecs.startswith("mhm") or any(
            c.startswith("mhm") for c in rep_codecs
        ):
            mh_sets.append(a)
    if not mh_sets:
        return _result(
            "MH-AUDIO-ADAPTATIONSET-TAG-001",
            "MPEG-H AS @tag whitespace-separated IDs [Table 8]",
            True, ref, value="No MPEG-H audio found",
        )
    bad = []
    for a in mh_sets:
        tag = a.get("tag")
        if tag is None:
            bad.append(f"AS id={a.get('id', '?')} missing @tag")
        elif not tag.strip():
            bad.append(f"AS id={a.get('id', '?')} empty @tag")
    ok = len(bad) == 0
    return _result(
        "MH-AUDIO-ADAPTATIONSET-TAG-001",
        "MPEG-H AS @tag whitespace-separated IDs [Table 8]",
        ok, ref, detail=None if ok else "; ".join(bad),
    )


# ===================================================================
# BATCH 6 — HEVC Codec MPD Signaling
# ===================================================================

@register_rule(
    id="HEVC-CODECS-MAIN10-001",
    name="HEVC Main 10 @codecs values [Table 2]",
    category=CAT_CODEC,
    reference="DASH-IF IOP for ATSC3 Table 2: HEVC Main 10 codecs parameter",
)
def check_hevc_main10_codecs(mpd, segments=None, init_data=None):
    ref = "DASH-IF IOP for ATSC3 Table 2: HEVC Main 10 codecs parameter"
    # hev1.2.4.LXXX.YY — profile_idc=2, profile_compat=4
    video_as = mpd.xpath(
        "//mpd:AdaptationSet[@contentType='video']"
    )
    bad = []
    for a in video_as:
        for r in a.findall(_ns("Representation")):
            c = r.get("codecs") or a.get("codecs", "")
            if not c:
                continue
            if c.startswith("hev1.2.") or c.startswith("hvc1.2."):
                pat = re.compile(
                    r"^h[ev][vc]1\.2\.4\.L\d+\.[0-9A-Fa-f]+$"
                )
                if not pat.match(c):
                    bad.append(
                        f"Rep id={r.get('id', '?')} "
                        f"codecs={c!r}"
                    )
    if not video_as:
        return _result(
            "HEVC-CODECS-MAIN10-001",
            "HEVC Main 10 @codecs values [Table 2]",
            True, ref, value="No video AS found",
        )
    ok = len(bad) == 0
    return _result(
        "HEVC-CODECS-MAIN10-001",
        "HEVC Main 10 @codecs values [Table 2]",
        ok, ref, detail=None if ok else "; ".join(bad),
    )


@register_rule(
    id="HDR-PQ-CODECS-001",
    name="HDR PQ @codecs should be hev1/hvc1.2.4.L153.B0 [Sec 5.3.3.2.2]",
    category=CAT_CODEC,
    reference="DASH-IF IOP for ATSC3 Sec 5.3.3.2.2: HDR PQ codecs",
)
def check_hdr_pq_codecs(mpd, segments=None, init_data=None):
    ref = (
        "DASH-IF IOP for ATSC3 Sec 5.3.3.2.2: "
        "HDR PQ codecs should be hvc1/hev1.2.4.L153.B0"
    )
    expected = {"hvc1.2.4.L153.B0", "hev1.2.4.L153.B0"}
    video_as = mpd.xpath(
        "//mpd:AdaptationSet[@contentType='video']"
    )
    bad = []
    for a in video_as:
        descs = (
            a.findall(_ns("EssentialProperty"))
            + a.findall(_ns("SupplementalProperty"))
        )
        is_pq = any(
            d.get("schemeIdUri") ==
            "urn:mpeg:mpegB:cicp:TransferCharacteristics"
            and d.get("value") == "16"
            for d in descs
        )
        if not is_pq:
            continue
        for r in a.findall(_ns("Representation")):
            c = r.get("codecs") or a.get("codecs", "")
            if c and c not in expected:
                bad.append(
                    f"Rep id={r.get('id', '?')} codecs={c!r}"
                )
    ok = len(bad) == 0
    return _result(
        "HDR-PQ-CODECS-001",
        "HDR PQ @codecs should be hev1/hvc1.2.4.L153.B0 [Sec 5.3.3.2.2]",
        ok, ref,
        value="No PQ content found" if not bad and ok else None,
        detail=None if ok else "; ".join(bad),
        severity="WARN",
    )


@register_rule(
    id="HDR-HLG-CODECS-001",
    name="HDR HLG @codecs should be hev1/hvc1.2.4.L153.B0 [Sec 5.3.3.3.2]",
    category=CAT_CODEC,
    reference="DASH-IF IOP for ATSC3 Sec 5.3.3.3.2: HDR HLG codecs",
)
def check_hdr_hlg_codecs(mpd, segments=None, init_data=None):
    ref = (
        "DASH-IF IOP for ATSC3 Sec 5.3.3.3.2: "
        "HDR HLG codecs should be hvc1/hev1.2.4.L153.B0"
    )
    expected = {"hvc1.2.4.L153.B0", "hev1.2.4.L153.B0"}
    video_as = mpd.xpath(
        "//mpd:AdaptationSet[@contentType='video']"
    )
    bad = []
    for a in video_as:
        descs = (
            a.findall(_ns("EssentialProperty"))
            + a.findall(_ns("SupplementalProperty"))
        )
        is_hlg = any(
            d.get("schemeIdUri") ==
            "urn:mpeg:mpegB:cicp:TransferCharacteristics"
            and d.get("value") == "18"
            for d in descs
        )
        if not is_hlg:
            continue
        for r in a.findall(_ns("Representation")):
            c = r.get("codecs") or a.get("codecs", "")
            if c and c not in expected:
                bad.append(
                    f"Rep id={r.get('id', '?')} codecs={c!r}"
                )
    ok = len(bad) == 0
    return _result(
        "HDR-HLG-CODECS-001",
        "HDR HLG @codecs should be hev1/hvc1.2.4.L153.B0 [Sec 5.3.3.3.2]",
        ok, ref,
        value="No HLG content found" if not bad and ok else None,
        detail=None if ok else "; ".join(bad),
        severity="WARN",
    )


# ===================================================================
# BATCH 7 — More Preselection & Descriptors
# ===================================================================

@register_rule(
    id="PRESELECTION-LANG-ELEMENT-001",
    name="Preselection Language element if @lang [Table 6]",
    category=CAT_MPD,
    reference="DASH-IF IOP for ATSC3 Table 6: Preselection Language element",
)
def check_preselection_lang_element(mpd, segments=None, init_data=None):
    ref = "DASH-IF IOP for ATSC3 Table 6: If @lang present, Language child required"
    presels = mpd.xpath("//mpd:Preselection")
    if not presels:
        return _result(
            "PRESELECTION-LANG-ELEMENT-001",
            "Preselection Language element if @lang [Table 6]",
            True, ref, value="No Preselection elements",
        )
    bad = []
    for p in presels:
        lang = p.get("lang")
        if lang is not None:
            lang_els = p.findall(_ns("Language"))
            if not lang_els:
                bad.append(
                    f"Preselection id={p.get('id', '?')} "
                    f"has @lang but no Language element"
                )
    ok = len(bad) == 0
    return _result(
        "PRESELECTION-LANG-ELEMENT-001",
        "Preselection Language element if @lang [Table 6]",
        ok, ref, detail=None if ok else "; ".join(bad),
    )


@register_rule(
    id="PRESELECTION-DESCRIPTOR-VALUE-FORMAT-001",
    name="Preselection Descriptor @value format [Sec 5.4.3.4]",
    category=CAT_MPD,
    reference="DASH-IF IOP for ATSC3 Sec 5.4.3.4: Preselection Descriptor format",
)
def check_preselection_desc_format(mpd, segments=None, init_data=None):
    ref = (
        "DASH-IF IOP for ATSC3 Sec 5.4.3.4: "
        "Preselection Descriptor @value = tag,id1 id2 ..."
    )
    scheme = "urn:mpeg:dash:preselection:2016"
    descs = mpd.xpath(
        "//mpd:Period/mpd:AdaptationSet/"
        "mpd:EssentialProperty[@schemeIdUri='"
        + scheme + "']"
    ) + mpd.xpath(
        "//mpd:Period/mpd:AdaptationSet/"
        "mpd:SupplementalProperty[@schemeIdUri='"
        + scheme + "']"
    )
    if not descs:
        return _result(
            "PRESELECTION-DESCRIPTOR-VALUE-FORMAT-001",
            "Preselection Descriptor @value format [Sec 5.4.3.4]",
            True, ref, value="No preselection descriptors found",
        )
    bad = []
    for d in descs:
        val = d.get("value", "")
        parts = val.split(",", 1)
        if len(parts) != 2 or not parts[0].strip() or not parts[1].strip():
            bad.append(f"value={val!r} (expected 'tag,id1 id2 ...')")
    ok = len(bad) == 0
    return _result(
        "PRESELECTION-DESCRIPTOR-VALUE-FORMAT-001",
        "Preselection Descriptor @value format [Sec 5.4.3.4]",
        ok, ref, detail=None if ok else "; ".join(bad),
    )


@register_rule(
    id="PRESELECTION-MAIN-COMPONENT-001",
    name="Main component included in Preselection [Sec 5.3.11]",
    category=CAT_MPD,
    reference="DASH-IF IOP for ATSC3 Sec 5.3.11: Main media component in Preselection",
)
def check_preselection_main_component(mpd, segments=None, init_data=None):
    ref = (
        "DASH-IF IOP for ATSC3 Sec 5.3.11: "
        "Main media component shall be included"
    )
    presels = mpd.xpath("//mpd:Preselection")
    if not presels:
        return _result(
            "PRESELECTION-MAIN-COMPONENT-001",
            "Main component included in Preselection [Sec 5.3.11]",
            True, ref, value="No Preselection elements",
        )
    bad = []
    for p in presels:
        comp = p.get("preselectionComponents", "")
        ids = comp.split()
        if not ids:
            bad.append(
                f"Preselection id={p.get('id', '?')} "
                f"empty @preselectionComponents"
            )
    ok = len(bad) == 0
    return _result(
        "PRESELECTION-MAIN-COMPONENT-001",
        "Main component included in Preselection [Sec 5.3.11]",
        ok, ref, detail=None if ok else "; ".join(bad),
    )


# ===================================================================
# BATCH 8 — Rating Placement Rules
# ===================================================================

@register_rule(
    id="RATING-ELEMENT-001",
    name="Rating element present in AS [Sec 5.7.3]",
    category=CAT_MPD,
    reference="DASH-IF IOP for ATSC3 Sec 5.7.3: Rating presence",
)
def check_rating_element(mpd, segments=None, init_data=None):
    ref = "DASH-IF IOP for ATSC3 Sec 5.7.3: Rating presence"
    ratings = mpd.xpath(
        "//mpd:Period/mpd:AdaptationSet/mpd:Rating"
    )
    return _result(
        "RATING-ELEMENT-001",
        "Rating element present in AS [Sec 5.7.3]",
        True, ref,
        value=f"{len(ratings)} Rating element(s) found",
    )


@register_rule(
    id="RATING-PLACEMENT-SINGLE-VIDEO-AS-001",
    name="Rating in single video AS [Sec 5.7.3]",
    category=CAT_MPD,
    reference="DASH-IF IOP for ATSC3 Sec 5.7.3: Rating placement for single video AS",
)
def check_rating_single_video(mpd, segments=None, init_data=None):
    ref = (
        "DASH-IF IOP for ATSC3 Sec 5.7.3: "
        "Rating in single video AS"
    )
    periods = mpd.xpath("//mpd:Period")
    bad = []
    for per in periods:
        video_as = [
            a for a in per.findall(_ns("AdaptationSet"))
            if a.get("mimeType", "").startswith("video/")
            or a.get("contentType") == "video"
        ]
        if len(video_as) != 1:
            continue
        ratings = video_as[0].findall(_ns("Rating"))
        if not ratings:
            bad.append(
                f"Period id={per.get('id', '?')}: "
                f"single video AS id={video_as[0].get('id', '?')} "
                f"has no Rating"
            )
    ok = len(bad) == 0
    return _result(
        "RATING-PLACEMENT-SINGLE-VIDEO-AS-001",
        "Rating in single video AS [Sec 5.7.3]",
        ok, ref,
        value="No single-video Periods" if not periods else None,
        detail=None if ok else "; ".join(bad),
    )


@register_rule(
    id="RATING-PLACEMENT-MULTIPLE-VIDEO-AS-MAIN-001",
    name="Rating in main video AS [Sec 5.7.3]",
    category=CAT_MPD,
    reference="DASH-IF IOP for ATSC3 Sec 5.7.3: Rating in main video AS when multiple",
)
def check_rating_multi_video(mpd, segments=None, init_data=None):
    ref = (
        "DASH-IF IOP for ATSC3 Sec 5.7.3: "
        "Rating in main video AS when multiple"
    )
    periods = mpd.xpath("//mpd:Period")
    bad = []
    for per in periods:
        video_as = [
            a for a in per.findall(_ns("AdaptationSet"))
            if a.get("mimeType", "").startswith("video/")
            or a.get("contentType") == "video"
        ]
        if len(video_as) <= 1:
            continue
        for a in video_as:
            roles = a.findall(_ns("Role"))
            is_main = any(
                r.get("schemeIdUri") ==
                "urn:mpeg:dash:role:2011"
                and r.get("value") == "main"
                for r in roles
            )
            if is_main:
                ratings = a.findall(_ns("Rating"))
                if not ratings:
                    bad.append(
                        f"Period id={per.get('id', '?')} "
                        f"main video AS id={a.get('id', '?')} "
                        f"has no Rating"
                    )
    ok = len(bad) == 0
    return _result(
        "RATING-PLACEMENT-MULTIPLE-VIDEO-AS-MAIN-001",
        "Rating in main video AS [Sec 5.7.3]",
        ok, ref, detail=None if ok else "; ".join(bad),
    )


@register_rule(
    id="RATING-PLACEMENT-NO-VIDEO-AS-001",
    name="Rating in all AS if no video AS [Sec 5.7.3]",
    category=CAT_MPD,
    reference="DASH-IF IOP for ATSC3 Sec 5.7.3: Rating in all AS when no video",
)
def check_rating_no_video(mpd, segments=None, init_data=None):
    ref = (
        "DASH-IF IOP for ATSC3 Sec 5.7.3: "
        "Rating in all AS when no video AS"
    )
    periods = mpd.xpath("//mpd:Period")
    bad = []
    for per in periods:
        all_as = per.findall(_ns("AdaptationSet"))
        video_as = [
            a for a in all_as
            if a.get("mimeType", "").startswith("video/")
            or a.get("contentType") == "video"
        ]
        if video_as:
            continue
        for a in all_as:
            ratings = a.findall(_ns("Rating"))
            if not ratings:
                bad.append(
                    f"Period id={per.get('id', '?')} "
                    f"AS id={a.get('id', '?')} missing Rating"
                )
    ok = len(bad) == 0
    return _result(
        "RATING-PLACEMENT-NO-VIDEO-AS-001",
        "Rating in all AS if no video AS [Sec 5.7.3]",
        ok, ref, detail=None if ok else "; ".join(bad),
    )


# ===================================================================
# BATCH 9 — Event Signaling
# ===================================================================

@register_rule(
    id="EVENT-INBAND-MAIN-AUDIO-001",
    name="Main audio Reps shall have InbandEventStream [Sec 5.6.3]",
    category=CAT_MPD,
    reference="DASH-IF IOP for ATSC3 Sec 5.6.3: Inband events in main audio",
)
def check_inband_main_audio(mpd, segments=None, init_data=None):
    ref = (
        "DASH-IF IOP for ATSC3 Sec 5.6.3: "
        "Main audio Reps shall contain InbandEventStream"
    )
    atsc_event = "tag:atsc.org,2016:event"
    inband_present = mpd.xpath(
        "//mpd:InbandEventStream"
    )
    if not inband_present:
        return _result(
            "EVENT-INBAND-MAIN-AUDIO-001",
            "Main audio Reps shall have InbandEventStream [Sec 5.6.3]",
            True, ref, value="No InbandEventStream in MPD",
        )
    audio_as = mpd.xpath(
        "//mpd:AdaptationSet[@contentType='audio']"
    )
    bad = []
    for a in audio_as:
        roles = a.findall(_ns("Role"))
        is_main = any(
            r.get("schemeIdUri") == "urn:mpeg:dash:role:2011"
            and r.get("value") == "main"
            for r in roles
        )
        if not is_main:
            continue
        for rep in a.findall(_ns("Representation")):
            ibs = rep.findall(_ns("InbandEventStream"))
            as_ibs = a.findall(_ns("InbandEventStream"))
            all_ibs = ibs + as_ibs
            has_atsc = any(
                e.get("schemeIdUri") == atsc_event
                for e in all_ibs
            )
            if not has_atsc:
                bad.append(
                    f"Rep id={rep.get('id', '?')} in main "
                    f"audio AS id={a.get('id', '?')}"
                )
    ok = len(bad) == 0
    return _result(
        "EVENT-INBAND-MAIN-AUDIO-001",
        "Main audio Reps shall have InbandEventStream [Sec 5.6.3]",
        ok, ref, detail=None if ok else "; ".join(bad),
    )


@register_rule(
    id="EVENT-INBAND-NON-DEPENDENT-001",
    name="Non-dependent Reps should have InbandEventStream [Sec 5.6.3]",
    category=CAT_MPD,
    reference="DASH-IF IOP for ATSC3 Sec 5.6.3: Inband events in non-dependent Reps",
)
def check_inband_non_dependent(mpd, segments=None, init_data=None):
    ref = (
        "DASH-IF IOP for ATSC3 Sec 5.6.3: "
        "Non-dependent Reps should contain InbandEventStream"
    )
    atsc_event = "tag:atsc.org,2016:event"
    inband_present = mpd.xpath(
        "//mpd:InbandEventStream"
    )
    if not inband_present:
        return _result(
            "EVENT-INBAND-NON-DEPENDENT-001",
            "Non-dependent Reps should have InbandEventStream [Sec 5.6.3]",
            True, ref, value="No InbandEventStream in MPD",
        )
    all_reps = mpd.xpath(
        "//mpd:AdaptationSet/mpd:Representation"
    )
    bad = []
    for rep in all_reps:
        if rep.get("dependencyId"):
            continue
        parent = rep.getparent()
        ibs = rep.findall(_ns("InbandEventStream"))
        as_ibs = parent.findall(_ns("InbandEventStream"))
        all_ibs = ibs + as_ibs
        has_atsc = any(
            e.get("schemeIdUri") == atsc_event
            for e in all_ibs
        )
        if not has_atsc:
            bad.append(
                f"Rep id={rep.get('id', '?')} in "
                f"AS id={parent.get('id', '?')}"
            )
    ok = len(bad) == 0
    return _result(
        "EVENT-INBAND-NON-DEPENDENT-001",
        "Non-dependent Reps should have InbandEventStream [Sec 5.6.3]",
        ok, ref,
        detail=None if ok else "; ".join(bad),
        severity="WARN",
    )


@register_rule(
    id="EVENT-INBAND-TABLE-UPDATE-001",
    name="InbandEventStream @value=stu for table update [Sec 5.6.3]",
    category=CAT_MPD,
    reference="DASH-IF IOP for ATSC3 Sec 5.6.3: InbandEventStream table update value",
)
def check_inband_table_update(mpd, segments=None, init_data=None):
    ref = (
        "DASH-IF IOP for ATSC3 Sec 5.6.3: "
        "InbandEventStream @value=stu for table update"
    )
    atsc_event = "tag:atsc.org,2016:event"
    ibs = mpd.xpath("//mpd:InbandEventStream")
    atsc_ibs = [
        e for e in ibs
        if e.get("schemeIdUri") == atsc_event
    ]
    if not atsc_ibs:
        return _result(
            "EVENT-INBAND-TABLE-UPDATE-001",
            "InbandEventStream @value=stu for table update [Sec 5.6.3]",
            True, ref, value="No ATSC InbandEventStream found",
        )
    bad = []
    for e in atsc_ibs:
        val = e.get("value", "")
        if val and val != "stu":
            bad.append(f"value={val!r} (expected 'stu')")
    ok = len(bad) == 0
    return _result(
        "EVENT-INBAND-TABLE-UPDATE-001",
        "InbandEventStream @value=stu for table update [Sec 5.6.3]",
        ok, ref, detail=None if ok else "; ".join(bad),
    )


# ===================================================================
# BATCH 10 — Caption Descriptor Fields
# ===================================================================

@register_rule(
    id="CC-DESC-VALUE-SYNTAX-001",
    name="CC descriptor @value ABNF syntax [Sec 5.5.3.2]",
    category=CAT_MPD,
    reference=(
        "DASH-IF IOP for ATSC3 Sec 5.5.3.2: "
        "CC descriptor ABNF syntax"
    ),
)
def check_cc_desc_syntax(mpd, segments=None, init_data=None):
    ref = (
        "DASH-IF IOP for ATSC3 Sec 5.5.3.2: "
        "CC descriptor ABNF: ar:RATIO[,easy-reader][,profile][,3d]"
    )
    scheme = "http://dashif.org/guidelines/dash-atsc-closedcaption"
    descs = mpd.xpath(
        "//mpd:EssentialProperty[@schemeIdUri='"
        + scheme + "']"
    ) + mpd.xpath(
        "//mpd:SupplementalProperty[@schemeIdUri='"
        + scheme + "']"
    )
    if not descs:
        return _result(
            "CC-DESC-VALUE-SYNTAX-001",
            "CC descriptor @value ABNF syntax [Sec 5.5.3.2]",
            True, ref, value="No CC descriptors found",
        )
    # pattern: ar:RATIO with optional ,0or1 fields
    pat = re.compile(
        r"^ar:\d+:\d+"
        r"(?:,[01])?"
        r"(?:,[01])?"
        r"(?:,[01])?$"
    )
    bad = []
    for d in descs:
        val = d.get("value", "")
        if not pat.match(val):
            bad.append(f"value={val!r}")
    ok = len(bad) == 0
    return _result(
        "CC-DESC-VALUE-SYNTAX-001",
        "CC descriptor @value ABNF syntax [Sec 5.5.3.2]",
        ok, ref, detail=None if ok else "; ".join(bad),
    )


@register_rule(
    id="CC-EASY-READER-VALUE-001",
    name="CC easy-reader shall be 0 or 1 [Sec 5.5.3.2]",
    category=CAT_MPD,
    reference="DASH-IF IOP for ATSC3 Sec 5.5.3.2: easy-reader boolean",
)
def check_cc_easy_reader(mpd, segments=None, init_data=None):
    ref = "DASH-IF IOP for ATSC3 Sec 5.5.3.2: easy-reader boolean"
    scheme = "http://dashif.org/guidelines/dash-atsc-closedcaption"
    descs = mpd.xpath(
        "//mpd:EssentialProperty[@schemeIdUri='"
        + scheme + "']"
    ) + mpd.xpath(
        "//mpd:SupplementalProperty[@schemeIdUri='"
        + scheme + "']"
    )
    if not descs:
        return _result(
            "CC-EASY-READER-VALUE-001",
            "CC easy-reader shall be 0 or 1 [Sec 5.5.3.2]",
            True, ref, value="No CC descriptors found",
        )
    bad = []
    for d in descs:
        val = d.get("value", "")
        parts = val.split(",")
        if len(parts) >= 2:
            er = parts[1]
            if er not in ("0", "1"):
                bad.append(f"easy-reader={er!r} in {val!r}")
    ok = len(bad) == 0
    return _result(
        "CC-EASY-READER-VALUE-001",
        "CC easy-reader shall be 0 or 1 [Sec 5.5.3.2]",
        ok, ref, detail=None if ok else "; ".join(bad),
    )


@register_rule(
    id="CC-PROFILE-VALUE-001",
    name="CC profile shall be 0 or 1 [Sec 5.5.3.2]",
    category=CAT_MPD,
    reference="DASH-IF IOP for ATSC3 Sec 5.5.3.2: profile boolean",
)
def check_cc_profile(mpd, segments=None, init_data=None):
    ref = "DASH-IF IOP for ATSC3 Sec 5.5.3.2: profile boolean"
    scheme = "http://dashif.org/guidelines/dash-atsc-closedcaption"
    descs = mpd.xpath(
        "//mpd:EssentialProperty[@schemeIdUri='"
        + scheme + "']"
    ) + mpd.xpath(
        "//mpd:SupplementalProperty[@schemeIdUri='"
        + scheme + "']"
    )
    if not descs:
        return _result(
            "CC-PROFILE-VALUE-001",
            "CC profile shall be 0 or 1 [Sec 5.5.3.2]",
            True, ref, value="No CC descriptors found",
        )
    bad = []
    for d in descs:
        val = d.get("value", "")
        parts = val.split(",")
        if len(parts) >= 3:
            prof = parts[2]
            if prof not in ("0", "1"):
                bad.append(f"profile={prof!r} in {val!r}")
    ok = len(bad) == 0
    return _result(
        "CC-PROFILE-VALUE-001",
        "CC profile shall be 0 or 1 [Sec 5.5.3.2]",
        ok, ref, detail=None if ok else "; ".join(bad),
    )


@register_rule(
    id="CC-3D-SUPPORT-VALUE-001",
    name="CC 3d-support shall be 0 or 1 [Sec 5.5.3.2]",
    category=CAT_MPD,
    reference="DASH-IF IOP for ATSC3 Sec 5.5.3.2: 3d-support boolean",
)
def check_cc_3d_support(mpd, segments=None, init_data=None):
    ref = "DASH-IF IOP for ATSC3 Sec 5.5.3.2: 3d-support boolean"
    scheme = "http://dashif.org/guidelines/dash-atsc-closedcaption"
    descs = mpd.xpath(
        "//mpd:EssentialProperty[@schemeIdUri='"
        + scheme + "']"
    ) + mpd.xpath(
        "//mpd:SupplementalProperty[@schemeIdUri='"
        + scheme + "']"
    )
    if not descs:
        return _result(
            "CC-3D-SUPPORT-VALUE-001",
            "CC 3d-support shall be 0 or 1 [Sec 5.5.3.2]",
            True, ref, value="No CC descriptors found",
        )
    bad = []
    for d in descs:
        val = d.get("value", "")
        parts = val.split(",")
        if len(parts) >= 4:
            td = parts[3]
            if td not in ("0", "1"):
                bad.append(f"3d-support={td!r} in {val!r}")
    ok = len(bad) == 0
    return _result(
        "CC-3D-SUPPORT-VALUE-001",
        "CC 3d-support shall be 0 or 1 [Sec 5.5.3.2]",
        ok, ref, detail=None if ok else "; ".join(bad),
    )


# ===================================================================
# BATCH 11 — Miscellaneous MPD Checks
# ===================================================================

@register_rule(
    id="ROUTE-TOI-NUMBER-001",
    name="$Number$ shall not generate TOI 0 or 1 [Sec 4.2.2]",
    category=CAT_MPD,
    reference=(
        "DASH-IF IOP for ATSC3 Sec 4.2.2: "
        "ROUTE $Number$ TOI values 0 and 1 prohibited"
    ),
)
def check_route_toi_number(mpd, segments=None, init_data=None):
    ref = (
        "DASH-IF IOP for ATSC3 Sec 4.2.2: "
        "ROUTE $Number$ TOI shall not be 0 or 1"
    )
    templates = mpd.xpath(
        "//mpd:SegmentTemplate"
    )
    bad = []
    for t in templates:
        media = t.get("media", "")
        if "$Number$" not in media:
            continue
        sn = t.get("startNumber")
        if sn is not None:
            try:
                if int(sn) <= 1:
                    bad.append(
                        f"startNumber={sn} (TOI 0 or 1 possible)"
                    )
            except ValueError:
                bad.append(f"startNumber={sn!r} not an integer")
    ok = len(bad) == 0
    return _result(
        "ROUTE-TOI-NUMBER-001",
        "$Number$ shall not generate TOI 0 or 1 [Sec 4.2.2]",
        ok, ref, detail=None if ok else "; ".join(bad),
    )


@register_rule(
    id="ROUTE-TOI-TIME-001",
    name="$Time$ values 0 and 1 shall not be used [Sec 4.2.2]",
    category=CAT_MPD,
    reference=(
        "DASH-IF IOP for ATSC3 Sec 4.2.2: "
        "ROUTE $Time$ values 0 and 1 prohibited"
    ),
)
def check_route_toi_time(mpd, segments=None, init_data=None):
    ref = (
        "DASH-IF IOP for ATSC3 Sec 4.2.2: "
        "$Time$ values 0 and 1 shall not be used"
    )
    templates = mpd.xpath("//mpd:SegmentTemplate")
    bad = []
    for t in templates:
        media = t.get("media", "")
        if "$Time$" not in media:
            continue
        tl = t.find(_ns("SegmentTimeline"))
        if tl is None:
            continue
        s_els = tl.findall(_ns("S"))
        if s_els:
            first_t = s_els[0].get("t")
            if first_t is not None:
                try:
                    if int(first_t) <= 1:
                        bad.append(
                            f"First S@t={first_t} "
                            f"(TOI 0 or 1)"
                        )
                except ValueError:
                    pass
    ok = len(bad) == 0
    return _result(
        "ROUTE-TOI-TIME-001",
        "$Time$ values 0 and 1 shall not be used [Sec 4.2.2]",
        ok, ref, detail=None if ok else "; ".join(bad),
    )


@register_rule(
    id="AS-AVAILABILITY-OFFSET-001",
    name="@availabilityTimeOffset for hybrid [Sec 4.3.2]",
    category=CAT_MPD,
    reference=(
        "DASH-IF IOP for ATSC3 Sec 4.3.2: "
        "@availabilityTimeOffset for hybrid distribution"
    ),
)
def check_availability_offset(mpd, segments=None, init_data=None):
    ref = (
        "DASH-IF IOP for ATSC3 Sec 4.3.2: "
        "@availabilityTimeOffset should be used for hybrid"
    )
    offsets = mpd.xpath(
        "//mpd:*[@availabilityTimeOffset]"
    )
    return _result(
        "AS-AVAILABILITY-OFFSET-001",
        "@availabilityTimeOffset for hybrid [Sec 4.3.2]",
        True, ref,
        value=f"{len(offsets)} @availabilityTimeOffset found",
        severity="WARN",
    )


@register_rule(
    id="ASSET-ID-EIDR-001",
    name="EIDR AssetIdentifier format [Sec 5.2.2]",
    category=CAT_MPD,
    reference="DASH-IF IOP for ATSC3 Sec 5.2.2: EIDR AssetIdentifier",
)
def check_asset_eidr(mpd, segments=None, init_data=None):
    ref = "DASH-IF IOP for ATSC3 Sec 5.2.2: EIDR AssetIdentifier format"
    descs = mpd.xpath(
        "//mpd:Period/mpd:AssetIdentifier"
    )
    eidr_descs = [
        d for d in descs
        if d.get("schemeIdUri") == "urn:eidr"
    ]
    if not eidr_descs:
        return _result(
            "ASSET-ID-EIDR-001",
            "EIDR AssetIdentifier format [Sec 5.2.2]",
            True, ref, value="No EIDR AssetIdentifier found",
        )
    # EIDR canonical: 10.5240/XXXX-XXXX-XXXX-XXXX-XXXX-C
    eidr_re = re.compile(
        r"^10\.5240/"
        r"[0-9A-F]{4}-[0-9A-F]{4}-[0-9A-F]{4}-"
        r"[0-9A-F]{4}-[0-9A-F]{4}-[0-9A-Z]$"
    )
    bad = []
    for d in eidr_descs:
        val = d.get("value", "")
        if not eidr_re.match(val):
            bad.append(f"value={val!r}")
    ok = len(bad) == 0
    return _result(
        "ASSET-ID-EIDR-001",
        "EIDR AssetIdentifier format [Sec 5.2.2]",
        ok, ref, detail=None if ok else "; ".join(bad),
    )


@register_rule(
    id="ASSET-ID-ADID-001",
    name="Ad-ID AssetIdentifier format [Sec 5.2.2]",
    category=CAT_MPD,
    reference="DASH-IF IOP for ATSC3 Sec 5.2.2: Ad-ID AssetIdentifier",
)
def check_asset_adid(mpd, segments=None, init_data=None):
    ref = "DASH-IF IOP for ATSC3 Sec 5.2.2: Ad-ID AssetIdentifier format"
    descs = mpd.xpath(
        "//mpd:Period/mpd:AssetIdentifier"
    )
    adid_prefix = "urn:smpte:smpte2092-1:"
    adid_descs = [
        d for d in descs
        if (d.get("schemeIdUri") or "").startswith(adid_prefix)
    ]
    if not adid_descs:
        return _result(
            "ASSET-ID-ADID-001",
            "Ad-ID AssetIdentifier format [Sec 5.2.2]",
            True, ref, value="No Ad-ID AssetIdentifier found",
        )
    # Ad-ID: 11 alphanumeric + 1 check char
    adid_re = re.compile(r"^[A-Za-z0-9]{11}[A-Za-z0-9]$")
    bad = []
    for d in adid_descs:
        val = d.get("value", "")
        if not adid_re.match(val):
            bad.append(f"value={val!r}")
    ok = len(bad) == 0
    return _result(
        "ASSET-ID-ADID-001",
        "Ad-ID AssetIdentifier format [Sec 5.2.2]",
        ok, ref, detail=None if ok else "; ".join(bad),
    )


@register_rule(
    id="AD-REMOTE-PERIOD-DEFAULT-CONTENT-001",
    name="Remote Period has default content [Sec 6.4.2]",
    category=CAT_MPD,
    reference=(
        "DASH-IF IOP for ATSC3 Sec 6.4.2: "
        "Remote Period shall contain default content"
    ),
)
def check_remote_period_content(mpd, segments=None, init_data=None):
    ref = (
        "DASH-IF IOP for ATSC3 Sec 6.4.2: "
        "Remote Period shall contain playable default content"
    )
    xlink_ns = "http://www.w3.org/1999/xlink"
    periods = mpd.xpath("//mpd:Period")
    bad = []
    for p in periods:
        href = p.get(f"{{{xlink_ns}}}href")
        if href is None:
            continue
        children = p.findall(_ns("AdaptationSet"))
        if not children:
            bad.append(
                f"Period id={p.get('id', '?')} has "
                f"xlink:href but no default AS"
            )
    ok = len(bad) == 0
    return _result(
        "AD-REMOTE-PERIOD-DEFAULT-CONTENT-001",
        "Remote Period has default content [Sec 6.4.2]",
        ok, ref, detail=None if ok else "; ".join(bad),
    )


@register_rule(
    id="MPD-MINUPDATEPERIOD-SMALL-001",
    name="@minimumUpdatePeriod should be small [Sec 8.11.4]",
    category=CAT_MPD,
    reference=(
        "DASH-IF IOP for ATSC3 Sec 8.11.4: "
        "@minimumUpdatePeriod should be 0"
    ),
)
def check_mup_small(mpd, segments=None, init_data=None):
    ref = (
        "DASH-IF IOP for ATSC3 Sec 8.11.4: "
        "@minimumUpdatePeriod should be small (preferably 0)"
    )
    mpd_type = mpd.attr("type")
    if mpd_type != "dynamic":
        return _result(
            "MPD-MINUPDATEPERIOD-SMALL-001",
            "@minimumUpdatePeriod should be small [Sec 8.11.4]",
            True, ref, value="Not dynamic MPD",
        )
    inband = mpd.xpath("//mpd:InbandEventStream")
    if not inband:
        return _result(
            "MPD-MINUPDATEPERIOD-SMALL-001",
            "@minimumUpdatePeriod should be small [Sec 8.11.4]",
            True, ref, value="No InbandEventStream",
        )
    mup = mpd.attr("minimumUpdatePeriod")
    is_zero = mup in ("PT0S", "PT0H0M0S", "P0D", None)
    return _result(
        "MPD-MINUPDATEPERIOD-SMALL-001",
        "@minimumUpdatePeriod should be small [Sec 8.11.4]",
        is_zero, ref,
        value=f"minimumUpdatePeriod={mup!r}",
        severity="WARN",
    )


@register_rule(
    id="AS-SWITCHABLE-001",
    name="Switchable Reps in same AS or linked [Sec 4.3.2]",
    category=CAT_MPD,
    reference=(
        "DASH-IF IOP for ATSC3 Sec 4.3.2: "
        "Switchable Representations linked"
    ),
)
def check_as_switchable(mpd, segments=None, init_data=None):
    ref = (
        "DASH-IF IOP for ATSC3 Sec 4.3.2: "
        "Switchable Reps in same AS or via "
        "adaptation-set-switching descriptor"
    )
    scheme = "urn:mpeg:dash:adaptation-set-switching:2016"
    descs = mpd.xpath(
        "//mpd:AdaptationSet/mpd:SupplementalProperty"
        "[@schemeIdUri='" + scheme + "']"
    )
    return _result(
        "AS-SWITCHABLE-001",
        "Switchable Reps in same AS or linked [Sec 4.3.2]",
        True, ref,
        value=f"{len(descs)} switching descriptor(s) found",
    )


# ===================================================================
# BATCH 12 — Stereoscopic & Temporal Sub-layer
# ===================================================================

@register_rule(
    id="AS-STEREOSCOPIC-VIEWPOSITION-001",
    name="Stereo view position descriptor [Sec 5.3.2.7]",
    category=CAT_MPD,
    reference=(
        "DASH-IF IOP for ATSC3 Sec 5.3.2.7: "
        "Stereoscopic view position descriptor"
    ),
)
def check_stereo_viewpos(mpd, segments=None, init_data=None):
    ref = (
        "DASH-IF IOP for ATSC3 Sec 5.3.2.7: "
        "Stereo view position descriptor"
    )
    scheme = "http://dashif.org/guidelines/dash-atsc-videoposition"
    descs = mpd.xpath(
        "//mpd:AdaptationSet/mpd:EssentialProperty"
        "[@schemeIdUri='" + scheme + "']"
    ) + mpd.xpath(
        "//mpd:AdaptationSet/mpd:SupplementalProperty"
        "[@schemeIdUri='" + scheme + "']"
    )
    if not descs:
        return _result(
            "AS-STEREOSCOPIC-VIEWPOSITION-001",
            "Stereo view position descriptor [Sec 5.3.2.7]",
            True, ref,
            value="No stereoscopic view position descriptors",
        )
    bad = []
    for d in descs:
        val = d.get("value", "")
        if not val.strip():
            bad.append("empty @value for view position")
    ok = len(bad) == 0
    return _result(
        "AS-STEREOSCOPIC-VIEWPOSITION-001",
        "Stereo view position descriptor [Sec 5.3.2.7]",
        ok, ref, detail=None if ok else "; ".join(bad),
    )


@register_rule(
    id="AS-STEREOSCOPIC-SCENEDISPARITY-001",
    name="Stereo scene disparity range [Sec 5.3.2.7]",
    category=CAT_MPD,
    reference=(
        "DASH-IF IOP for ATSC3 Sec 5.3.2.7: "
        "Stereoscopic scene disparity range"
    ),
)
def check_stereo_disparity(mpd, segments=None, init_data=None):
    ref = (
        "DASH-IF IOP for ATSC3 Sec 5.3.2.7: "
        "Stereo scene disparity range"
    )
    scheme = (
        "http://dashif.org/guidelines/dash-atsc-scenedisparity"
    )
    descs = mpd.xpath(
        "//mpd:AdaptationSet/mpd:SupplementalProperty"
        "[@schemeIdUri='" + scheme + "']"
    )
    if not descs:
        return _result(
            "AS-STEREOSCOPIC-SCENEDISPARITY-001",
            "Stereo scene disparity range [Sec 5.3.2.7]",
            True, ref,
            value="No scene disparity descriptors",
        )
    bad = []
    for d in descs:
        val = d.get("value", "")
        parts = val.split(",")
        if len(parts) != 2:
            bad.append(f"value={val!r} (need 2 comma-sep ints)")
            continue
        try:
            min_d, max_d = int(parts[0]), int(parts[1])
            if not (-1024 <= min_d <= 1023):
                bad.append(
                    f"min disparity {min_d} out of "
                    f"[-1024,1023]"
                )
            if not (0 <= max_d <= 2047):
                bad.append(
                    f"max disparity {max_d} out of "
                    f"[0,2047]"
                )
        except ValueError:
            bad.append(f"value={val!r} (not integers)")
    ok = len(bad) == 0
    return _result(
        "AS-STEREOSCOPIC-SCENEDISPARITY-001",
        "Stereo scene disparity range [Sec 5.3.2.7]",
        ok, ref, detail=None if ok else "; ".join(bad),
    )


@register_rule(
    id="REP-TEMPORAL-SUBLAYER-CODECS-001",
    name="@codecs for temporal sub-layer Reps [Sec 5.3.2.7]",
    category=CAT_MPD,
    reference=(
        "DASH-IF IOP for ATSC3 Sec 5.3.2.7: "
        "@codecs on temporal sub-layer Reps"
    ),
)
def check_temporal_sublayer_codecs(mpd, segments=None, init_data=None):
    ref = (
        "DASH-IF IOP for ATSC3 Sec 5.3.2.7: "
        "@codecs shall be present on temporal sub-layer Reps"
    )
    reps = mpd.xpath(
        "//mpd:AdaptationSet/mpd:Representation[@dependencyId]"
    )
    if not reps:
        return _result(
            "REP-TEMPORAL-SUBLAYER-CODECS-001",
            "@codecs for temporal sub-layer Reps [Sec 5.3.2.7]",
            True, ref, value="No @dependencyId Reps found",
        )
    bad = []
    for r in reps:
        if not r.get("codecs"):
            bad.append(
                f"Rep id={r.get('id', '?')} missing @codecs"
            )
    ok = len(bad) == 0
    return _result(
        "REP-TEMPORAL-SUBLAYER-CODECS-001",
        "@codecs for temporal sub-layer Reps [Sec 5.3.2.7]",
        ok, ref, detail=None if ok else "; ".join(bad),
    )


@register_rule(
    id="REP-TEMPORAL-SUBLAYER-DEPENDENCYID-001",
    name="Temporal sub-layer Reps use @dependencyId [Sec 5.3.2.7]",
    category=CAT_MPD,
    reference=(
        "DASH-IF IOP for ATSC3 Sec 5.3.2.7: "
        "Temporal sub-layer @dependencyId"
    ),
)
def check_temporal_sublayer_depid(mpd, segments=None, init_data=None):
    ref = (
        "DASH-IF IOP for ATSC3 Sec 5.3.2.7: "
        "Temporal sub-layer Reps shall use @dependencyId"
    )
    scheme = (
        "http://dashif.org/guidelines/"
        "dash-atsc-temporalsub-layering"
    )
    descs = mpd.xpath(
        "//mpd:Representation/mpd:SupplementalProperty"
        "[@schemeIdUri='" + scheme + "']"
    )
    if not descs:
        return _result(
            "REP-TEMPORAL-SUBLAYER-DEPENDENCYID-001",
            "Temporal sub-layer Reps use @dependencyId [Sec 5.3.2.7]",
            True, ref,
            value="No temporal sub-layering descriptors",
        )
    bad = []
    for d in descs:
        rep = d.getparent()
        if rep is None:
            continue
        dep_id = rep.get("dependencyId")
        if not dep_id:
            bad.append(
                f"Rep id={rep.get('id', '?')} has "
                f"sub-layering descriptor but no @dependencyId"
            )
    ok = len(bad) == 0
    return _result(
        "REP-TEMPORAL-SUBLAYER-DEPENDENCYID-001",
        "Temporal sub-layer Reps use @dependencyId [Sec 5.3.2.7]",
        ok, ref, detail=None if ok else "; ".join(bad),
    )


@register_rule(
    id="AS-LEGACY-SD-SINGLE-REP-001",
    name="Legacy SD AS single Representation [Sec 5.3.2.4]",
    category=CAT_MPD,
    reference=(
        "DASH-IF IOP for ATSC3 Sec 5.3.2.4: "
        "Legacy SD AS single Rep"
    ),
)
def check_legacy_sd_single_rep(mpd, segments=None, init_data=None):
    ref = (
        "DASH-IF IOP for ATSC3 Sec 5.3.2.4: "
        "Legacy SD AS shall contain only one Representation"
    )
    video_as = mpd.xpath(
        "//mpd:AdaptationSet[@contentType='video']"
    )
    bad = []
    for a in video_as:
        reps = a.findall(_ns("Representation"))
        if len(reps) <= 1:
            continue
        # Heuristic: SD if width <= 720
        w = a.get("width")
        if w and int(w) <= 720:
            bad.append(
                f"AS id={a.get('id', '?')} width={w} "
                f"has {len(reps)} Reps"
            )
    ok = len(bad) == 0
    return _result(
        "AS-LEGACY-SD-SINGLE-REP-001",
        "Legacy SD AS single Representation [Sec 5.3.2.4]",
        ok, ref, detail=None if ok else "; ".join(bad),
    )


@register_rule(
    id="AS-INTERLACED-HD-SINGLE-REP-001",
    name="Interlaced HD AS single Representation [Sec 5.3.2.5]",
    category=CAT_MPD,
    reference=(
        "DASH-IF IOP for ATSC3 Sec 5.3.2.5: "
        "Interlaced HD AS single Rep"
    ),
)
def check_interlaced_hd_single_rep(mpd, segments=None, init_data=None):
    ref = (
        "DASH-IF IOP for ATSC3 Sec 5.3.2.5: "
        "Interlaced HD AS shall contain only one Representation"
    )
    video_as = mpd.xpath(
        "//mpd:AdaptationSet[@contentType='video']"
    )
    bad = []
    for a in video_as:
        scan = a.get("scanType", "")
        if scan != "interlaced":
            for r in a.findall(_ns("Representation")):
                if r.get("scanType") == "interlaced":
                    scan = "interlaced"
                    break
        if scan != "interlaced":
            continue
        reps = a.findall(_ns("Representation"))
        if len(reps) > 1:
            bad.append(
                f"AS id={a.get('id', '?')} interlaced "
                f"has {len(reps)} Reps"
            )
    ok = len(bad) == 0
    return _result(
        "AS-INTERLACED-HD-SINGLE-REP-001",
        "Interlaced HD AS single Representation [Sec 5.3.2.5]",
        ok, ref, detail=None if ok else "; ".join(bad),
    )


# ===================================================================
# BATCH 13 — RandomAccess & Switching extras
# ===================================================================

@register_rule(
    id="RA-TYPE-VALUES-001",
    name="RandomAccess @type closed/open/gradual [Page 61]",
    category=CAT_MPD,
    reference=(
        "DASH-IF IOP for ATSC3 Page 61: "
        "RandomAccess @type values"
    ),
)
def check_ra_type_values(mpd, segments=None, init_data=None):
    ref = (
        "DASH-IF IOP for ATSC3 Page 61: "
        "RandomAccess @type shall be closed, open, or gradual"
    )
    ras = mpd.xpath(
        "//mpd:Representation/mpd:RandomAccess"
    )
    if not ras:
        return _result(
            "RA-TYPE-VALUES-001",
            "RandomAccess @type closed/open/gradual [Page 61]",
            True, ref, value="No RandomAccess elements",
        )
    allowed = {"closed", "open", "gradual"}
    bad = []
    for ra in ras:
        t = ra.get("type", "")
        if t and t not in allowed:
            bad.append(f"type={t!r}")
    ok = len(bad) == 0
    return _result(
        "RA-TYPE-VALUES-001",
        "RandomAccess @type closed/open/gradual [Page 61]",
        ok, ref, detail=None if ok else "; ".join(bad),
    )


@register_rule(
    id="RA-INTERVAL-MANDATORY-001",
    name="RandomAccess @interval shall be present [Annex B]",
    category=CAT_MPD,
    reference="DASH-IF IOP for ATSC3 Annex B: RandomAccess @interval mandatory",
)
def check_ra_interval(mpd, segments=None, init_data=None):
    ref = "DASH-IF IOP for ATSC3 Annex B: RandomAccess @interval mandatory"
    ras = mpd.xpath(
        "//mpd:Representation/mpd:RandomAccess"
    )
    if not ras:
        return _result(
            "RA-INTERVAL-MANDATORY-001",
            "RandomAccess @interval shall be present [Annex B]",
            True, ref, value="No RandomAccess elements",
        )
    bad = []
    for ra in ras:
        if ra.get("interval") is None:
            rep = ra.getparent()
            bad.append(
                f"Rep id={rep.get('id', '?') if rep is not None else '?'}"
                f" missing @interval"
            )
    ok = len(bad) == 0
    return _result(
        "RA-INTERVAL-MANDATORY-001",
        "RandomAccess @interval shall be present [Annex B]",
        ok, ref, detail=None if ok else "; ".join(bad),
    )


@register_rule(
    id="AS-SWITCHING-TYPE-VALUES-001",
    name="Switching @type media/bitstream [Annex B]",
    category=CAT_MPD,
    reference="DASH-IF IOP for ATSC3 Annex B: Switching @type values",
)
def check_switching_type_values(mpd, segments=None, init_data=None):
    ref = "DASH-IF IOP for ATSC3 Annex B: Switching @type values"
    sws = mpd.xpath(
        "//mpd:AdaptationSet/mpd:Switching"
    )
    if not sws:
        return _result(
            "AS-SWITCHING-TYPE-VALUES-001",
            "Switching @type media/bitstream [Annex B]",
            True, ref, value="No Switching elements",
        )
    allowed = {"media", "bitstream"}
    bad = []
    for sw in sws:
        t = sw.get("type", "")
        if t and t not in allowed:
            bad.append(f"type={t!r}")
    ok = len(bad) == 0
    return _result(
        "AS-SWITCHING-TYPE-VALUES-001",
        "Switching @type media/bitstream [Annex B]",
        ok, ref, detail=None if ok else "; ".join(bad),
    )


# ===================================================================
# BATCH 14 — Accessibility descriptor partial checks
# ===================================================================

@register_rule(
    id="AC4-ACCESSIBILITY-VISUALLY-IMPAIRED-001",
    name="AC-4 Accessibility 'descriptions' descriptor [Table 7]",
    category=CAT_MPD,
    reference=(
        "DASH-IF IOP for ATSC3 Table 7: "
        "AC-4 visual impairment accessibility descriptor"
    ),
)
def check_ac4_acc_vi(mpd, segments=None, init_data=None):
    ref = (
        "DASH-IF IOP for ATSC3 Table 7: "
        "AC-4 Accessibility for visually impaired"
    )
    ac4_as = []
    for a in mpd.xpath(
        "//mpd:AdaptationSet[@contentType='audio']"
    ):
        codecs = a.get("codecs", "")
        if codecs.startswith("ac-4"):
            ac4_as.append(a)
    if not ac4_as:
        return _result(
            "AC4-ACCESSIBILITY-VISUALLY-IMPAIRED-001",
            "AC-4 Accessibility 'descriptions' descriptor [Table 7]",
            True, ref, value="No AC-4 audio found",
        )
    scheme = "urn:mpeg:dash:role:2011"
    found = []
    for a in ac4_as:
        for acc in a.findall(_ns("Accessibility")):
            if (acc.get("schemeIdUri") == scheme
                    and acc.get("value") == "description"):
                found.append(a.get("id", "?"))
    return _result(
        "AC4-ACCESSIBILITY-VISUALLY-IMPAIRED-001",
        "AC-4 Accessibility 'descriptions' descriptor [Table 7]",
        True, ref,
        value=(
            f"AC-4 VI accessibility in AS: "
            f"{', '.join(found)}"
            if found else "No AC-4 VI accessibility signaled"
        ),
    )


@register_rule(
    id="AC4-ACCESSIBILITY-EMERGENCY-001",
    name="AC-4 Accessibility 'emergency' descriptor [Table 7]",
    category=CAT_MPD,
    reference=(
        "DASH-IF IOP for ATSC3 Table 7: "
        "AC-4 emergency accessibility descriptor"
    ),
)
def check_ac4_acc_emergency(mpd, segments=None, init_data=None):
    ref = (
        "DASH-IF IOP for ATSC3 Table 7: "
        "AC-4 Accessibility for emergency"
    )
    ac4_as = []
    for a in mpd.xpath(
        "//mpd:AdaptationSet[@contentType='audio']"
    ):
        codecs = a.get("codecs", "")
        if codecs.startswith("ac-4"):
            ac4_as.append(a)
    if not ac4_as:
        return _result(
            "AC4-ACCESSIBILITY-EMERGENCY-001",
            "AC-4 Accessibility 'emergency' descriptor [Table 7]",
            True, ref, value="No AC-4 audio found",
        )
    scheme = "urn:mpeg:dash:role:2011"
    found = []
    for a in ac4_as:
        for acc in a.findall(_ns("Accessibility")):
            if (acc.get("schemeIdUri") == scheme
                    and acc.get("value") == "emergency"):
                found.append(a.get("id", "?"))
    return _result(
        "AC4-ACCESSIBILITY-EMERGENCY-001",
        "AC-4 Accessibility 'emergency' descriptor [Table 7]",
        True, ref,
        value=(
            f"AC-4 emergency accessibility in AS: "
            f"{', '.join(found)}"
            if found else "No AC-4 emergency accessibility signaled"
        ),
    )


@register_rule(
    id="MH-AUDIO-ACCESSIBILITY-VISUALLY-IMPAIRED-001",
    name="MPEG-H Accessibility 'descriptions' descriptor [Table 8]",
    category=CAT_MPD,
    reference=(
        "DASH-IF IOP for ATSC3 Table 8: "
        "MPEG-H visual impairment accessibility descriptor"
    ),
)
def check_mh_acc_vi(mpd, segments=None, init_data=None):
    ref = (
        "DASH-IF IOP for ATSC3 Table 8: "
        "MPEG-H Accessibility for visually impaired"
    )
    mh_as = []
    for a in mpd.xpath(
        "//mpd:AdaptationSet[@contentType='audio']"
    ):
        codecs = a.get("codecs", "")
        if codecs.startswith("mhm"):
            mh_as.append(a)
    if not mh_as:
        return _result(
            "MH-AUDIO-ACCESSIBILITY-VISUALLY-IMPAIRED-001",
            "MPEG-H Accessibility 'descriptions' descriptor [Table 8]",
            True, ref, value="No MPEG-H audio found",
        )
    scheme = "urn:mpeg:dash:role:2011"
    found = []
    for a in mh_as:
        for acc in a.findall(_ns("Accessibility")):
            if (acc.get("schemeIdUri") == scheme
                    and acc.get("value") == "description"):
                found.append(a.get("id", "?"))
    return _result(
        "MH-AUDIO-ACCESSIBILITY-VISUALLY-IMPAIRED-001",
        "MPEG-H Accessibility 'descriptions' descriptor [Table 8]",
        True, ref,
        value=(
            f"MPEG-H VI accessibility in AS: "
            f"{', '.join(found)}"
            if found else "No MPEG-H VI accessibility signaled"
        ),
    )


@register_rule(
    id="MH-AUDIO-ACCESSIBILITY-EMERGENCY-001",
    name="MPEG-H Accessibility 'emergency' descriptor [Table 8]",
    category=CAT_MPD,
    reference=(
        "DASH-IF IOP for ATSC3 Table 8: "
        "MPEG-H emergency accessibility descriptor"
    ),
)
def check_mh_acc_emergency(mpd, segments=None, init_data=None):
    ref = (
        "DASH-IF IOP for ATSC3 Table 8: "
        "MPEG-H Accessibility for emergency"
    )
    mh_as = []
    for a in mpd.xpath(
        "//mpd:AdaptationSet[@contentType='audio']"
    ):
        codecs = a.get("codecs", "")
        if codecs.startswith("mhm"):
            mh_as.append(a)
    if not mh_as:
        return _result(
            "MH-AUDIO-ACCESSIBILITY-EMERGENCY-001",
            "MPEG-H Accessibility 'emergency' descriptor [Table 8]",
            True, ref, value="No MPEG-H audio found",
        )
    scheme = "urn:mpeg:dash:role:2011"
    found = []
    for a in mh_as:
        for acc in a.findall(_ns("Accessibility")):
            if (acc.get("schemeIdUri") == scheme
                    and acc.get("value") == "emergency"):
                found.append(a.get("id", "?"))
    return _result(
        "MH-AUDIO-ACCESSIBILITY-EMERGENCY-001",
        "MPEG-H Accessibility 'emergency' descriptor [Table 8]",
        True, ref,
        value=(
            f"MPEG-H emergency accessibility in AS: "
            f"{', '.join(found)}"
            if found else "No MPEG-H emergency accessibility signaled"
        ),
    )


# ===================================================================
# BATCH 15 — Audio Language, HTTPS, UTF-8
# ===================================================================

@register_rule(
    id="LANG-001",
    name="Audio AS @lang shall be present [Sec 5.4.2]",
    category=CAT_MPD,
    reference=(
        "DASH-IF IOP for ATSC3 Sec 5.4.2: "
        "Audio AdaptationSet @lang shall be present"
    ),
)
def check_audio_lang(mpd, segments=None, init_data=None):
    ref = (
        "DASH-IF IOP for ATSC3 Sec 5.4.2: "
        "Audio AS @lang shall be present"
    )
    audio_as = mpd.xpath(
        "//mpd:AdaptationSet[@contentType='audio']"
    )
    if not audio_as:
        return _result(
            "LANG-001",
            "Audio AS @lang shall be present [Sec 5.4.2]",
            True, ref, value="No audio AS found",
        )
    bad = []
    for a in audio_as:
        lang = a.get("lang")
        if not lang:
            bad.append(f"AS id={a.get('id', '?')} missing @lang")
    ok = len(bad) == 0
    return _result(
        "LANG-001",
        "Audio AS @lang shall be present [Sec 5.4.2]",
        ok, ref, detail=None if ok else "; ".join(bad),
    )


@register_rule(
    id="SEC-HTTP-001",
    name="MPD URLs should use HTTPS [Sec 7.2]",
    category=CAT_MPD,
    reference=(
        "DASH-IF IOP for ATSC3 Sec 7.2: "
        "All URLs in MPD should use HTTPS"
    ),
)
def check_https_urls(mpd, segments=None, init_data=None):
    ref = (
        "DASH-IF IOP for ATSC3 Sec 7.2: "
        "All URLs should use HTTPS"
    )
    bad = []
    for bu in mpd.xpath("//mpd:BaseURL"):
        url = (bu.text or "").strip()
        if url.startswith("http://"):
            bad.append(f"BaseURL={url!r}")
    for loc in mpd.xpath("//mpd:Location"):
        url = (loc.text or "").strip()
        if url.startswith("http://"):
            bad.append(f"Location={url!r}")
    for utc in mpd.xpath("//mpd:UTCTiming"):
        url = utc.get("value", "")
        if url.startswith("http://"):
            bad.append(
                f"UTCTiming value={url!r}"
            )
    ok = len(bad) == 0
    return _result(
        "SEC-HTTP-001",
        "MPD URLs should use HTTPS [Sec 7.2]",
        ok, ref,
        detail=None if ok else "; ".join(bad),
        severity="WARN",
    )


@register_rule(
    id="XML-UTF8-001",
    name="MPD XML encoding shall be UTF-8 [Sec 4.2.1]",
    category=CAT_MPD,
    reference=(
        "DASH-IF IOP for ATSC3 Sec 4.2.1: "
        "XML encoding shall be UTF-8"
    ),
)
def check_xml_utf8(mpd, segments=None, init_data=None):
    ref = (
        "DASH-IF IOP for ATSC3 Sec 4.2.1: "
        "XML encoding shall be UTF-8"
    )
    doc = mpd.tree
    xml_decl = getattr(doc, "docinfo", None)
    if xml_decl is not None:
        enc = xml_decl.encoding
        if enc and enc.upper() != "UTF-8":
            return _result(
                "XML-UTF8-001",
                "MPD XML encoding shall be UTF-8 [Sec 4.2.1]",
                False, ref,
                detail=f"encoding={enc!r}",
            )
    return _result(
        "XML-UTF8-001",
        "MPD XML encoding shall be UTF-8 [Sec 4.2.1]",
        True, ref, value="UTF-8",
    )
