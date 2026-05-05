"""ATSC3 Profile rules — DASH-IF IOP for ATSC3 checks."""

from atsc3_validator.models import RuleStatus, ValidationResult
from atsc3_validator.rules.base import register_rule

CAT = "ATSC3 Profile"
ATSC_PROFILE_URI = "http://dashif.org/guidelines/dash-atsc-main"
BROADCAST_PROFILE = "urn:mpeg:dash:profile:isoff-broadcast:2015"


@register_rule(
    id="ATSC-3.1",
    name="ATSC3 profile in @profiles [Sec 3.1]",
    category=CAT,
    reference=(
        "DASH-IF IOP for ATSC3 Sec 3.1: @profiles shall include "
        "http://dashif.org/guidelines/dash-atsc-main"
    ),
)
def check_atsc_profile(mpd, segments=None, init_data=None):
    profiles = mpd.attr("profiles") or ""
    ok = ATSC_PROFILE_URI in profiles
    return ValidationResult(
        id="ATSC-3.1",
        name="ATSC3 profile in @profiles [Sec 3.1]",
        status=RuleStatus.PASS if ok else RuleStatus.FAIL,
        value=ATSC_PROFILE_URI if ok else profiles,
        reference=(
            "DASH-IF IOP for ATSC3 Sec 3.1: @profiles shall include "
            "http://dashif.org/guidelines/dash-atsc-main"
        ),
    )


@register_rule(
    id="ATSC-3.2",
    name="ISO BMFF Broadcast TV Profile signaled [Sec 3.2]",
    category=CAT,
    reference=(
        "DASH-IF IOP for ATSC3 Sec 3.2: Shall conform to "
        "ISO BMFF Broadcast TV Profile (ISO 23009-1 clause 8.11)"
    ),
)
def check_broadcast_profile(mpd, segments=None, init_data=None):
    profiles = mpd.attr("profiles") or ""
    ok = BROADCAST_PROFILE in profiles
    return ValidationResult(
        id="ATSC-3.2",
        name="ISO BMFF Broadcast TV Profile signaled [Sec 3.2]",
        status=RuleStatus.PASS if ok else RuleStatus.FAIL,
        reference=(
            "DASH-IF IOP for ATSC3 Sec 3.2: Shall conform to "
            "ISO BMFF Broadcast TV Profile (ISO 23009-1 clause 8.11)"
        ),
    )


@register_rule(
    id="ATSC-4.2.1a",
    name="MPD @type is dynamic [Sec 4.2.1]",
    category=CAT,
    reference="DASH-IF IOP for ATSC3 Sec 4.2.1: MPD @type shall be dynamic for broadcast",
)
def check_dynamic_type(mpd, segments=None, init_data=None):
    val = mpd.attr("type")
    ok = val == "dynamic"
    return ValidationResult(
        id="ATSC-4.2.1a",
        name="MPD @type is dynamic [Sec 4.2.1]",
        status=RuleStatus.PASS if ok else RuleStatus.FAIL,
        reference="DASH-IF IOP for ATSC3 Sec 4.2.1: MPD @type shall be dynamic for broadcast",
    )


@register_rule(
    id="ATSC-4.2.1c",
    name="UTCTiming element present [Sec 4.2.1]",
    category=CAT,
    reference=(
        "DASH-IF IOP for ATSC3 Sec 4.2.1: UTCTiming element "
        "shall be present for live streams"
    ),
)
def check_utc_timing_atsc(mpd, segments=None, init_data=None):
    found = mpd.xpath("//mpd:UTCTiming")
    scheme = found[0].get("schemeIdUri") if found else None
    ok = len(found) > 0
    return ValidationResult(
        id="ATSC-4.2.1c",
        name="UTCTiming element present [Sec 4.2.1]",
        status=RuleStatus.PASS if ok else RuleStatus.FAIL,
        value=scheme,
        reference=(
            "DASH-IF IOP for ATSC3 Sec 4.2.1: UTCTiming element "
            "shall be present for live streams"
        ),
    )


@register_rule(
    id="ATSC-4.3.1a",
    name="@minimumUpdatePeriod present [Sec 4.3.1]",
    category=CAT,
    reference=(
        "DASH-IF IOP for ATSC3 Sec 4.3.1: @minimumUpdatePeriod "
        "shall be present for broadcast distribution"
    ),
)
def check_minimum_update_period(mpd, segments=None, init_data=None):
    val = mpd.attr("minimumUpdatePeriod")
    ok = val is not None
    return ValidationResult(
        id="ATSC-4.3.1a",
        name="@minimumUpdatePeriod present [Sec 4.3.1]",
        status=RuleStatus.PASS if ok else RuleStatus.FAIL,
        value=val,
        reference=(
            "DASH-IF IOP for ATSC3 Sec 4.3.1: @minimumUpdatePeriod "
            "shall be present for broadcast distribution"
        ),
    )


@register_rule(
    id="ATSC-5.3.2.1",
    name="Non-multiplexed video Representation [Sec 5.3.2.1]",
    category=CAT,
    reference=(
        "DASH-IF IOP for ATSC3 Sec 5.3.2.1: Video shall use "
        "non-multiplexed Representations (video/mp4)"
    ),
)
def check_video_mime(mpd, segments=None, init_data=None):
    video_sets = mpd.xpath(
        "//mpd:AdaptationSet[@contentType='video']"
    )
    if not video_sets:
        return ValidationResult(
            id="ATSC-5.3.2.1",
            name="Non-multiplexed video Representation [Sec 5.3.2.1]",
            status=RuleStatus.WARN,
            reference=(
                "DASH-IF IOP for ATSC3 Sec 5.3.2.1: Video shall use "
                "non-multiplexed Representations (video/mp4)"
            ),
            detail="No video AdaptationSet found",
        )
    mime = video_sets[0].get("mimeType", "")
    ok = mime == "video/mp4"
    return ValidationResult(
        id="ATSC-5.3.2.1",
        name="Non-multiplexed video Representation [Sec 5.3.2.1]",
        status=RuleStatus.PASS if ok else RuleStatus.FAIL,
        value=mime,
        reference=(
            "DASH-IF IOP for ATSC3 Sec 5.3.2.1: Video shall use "
            "non-multiplexed Representations (video/mp4)"
        ),
    )


@register_rule(
    id="ATSC-5.4.1",
    name="Audio AdaptationSet present [Sec 5.4]",
    category=CAT,
    reference="DASH-IF IOP for ATSC3 Sec 5.4: Audio component expected in ATSC3 service",
)
def check_audio_present(mpd, segments=None, init_data=None):
    audio_sets = mpd.xpath(
        "//mpd:AdaptationSet[@contentType='audio']"
    )
    count = len(audio_sets)
    ok = count > 0
    return ValidationResult(
        id="ATSC-5.4.1",
        name="Audio AdaptationSet present [Sec 5.4]",
        status=RuleStatus.PASS if ok else RuleStatus.FAIL,
        value=f"{count} audio AdaptationSet(s)",
        reference="DASH-IF IOP for ATSC3 Sec 5.4: Audio component expected in ATSC3 service",
    )


@register_rule(
    id="ATSC-5.4.4.2a",
    name="AC-4 audio codec [Sec 5.4.4.2]",
    category=CAT,
    reference=(
        "A/342-2: AC-4 codec string format: "
        "ac-4.{bitstream_version}.{presentation_version}.{mdcompat}"
    ),
)
def check_ac4_codec(mpd, segments=None, init_data=None):
    audio_sets = mpd.xpath(
        "//mpd:AdaptationSet[@contentType='audio']"
    )
    if not audio_sets:
        return ValidationResult(
            id="ATSC-5.4.4.2a",
            name="AC-4 audio codec [Sec 5.4.4.2]",
            status=RuleStatus.FAIL,
            reference=(
                "A/342-2: AC-4 codec string format: "
                "ac-4.{bitstream_version}.{presentation_version}.{mdcompat}"
            ),
            detail="No audio AdaptationSet found",
        )
    codec = audio_sets[0].get("codecs", "")
    ok = codec.startswith("ac-4.")
    return ValidationResult(
        id="ATSC-5.4.4.2a",
        name="AC-4 audio codec [Sec 5.4.4.2]",
        status=RuleStatus.PASS if ok else RuleStatus.FAIL,
        value=codec,
        reference=(
            "A/342-2: AC-4 codec string format: "
            "ac-4.{bitstream_version}.{presentation_version}.{mdcompat}"
        ),
    )


@register_rule(
    id="ATSC-5.4.3",
    name="Audio language specified [Sec 5.4.3]",
    category=CAT,
    reference="DASH-IF IOP for ATSC3 Sec 5.4.3: Audio language shall be signaled",
)
def check_audio_lang(mpd, segments=None, init_data=None):
    audio_sets = mpd.xpath(
        "//mpd:AdaptationSet[@contentType='audio']"
    )
    if not audio_sets:
        return ValidationResult(
            id="ATSC-5.4.3",
            name="Audio language specified [Sec 5.4.3]",
            status=RuleStatus.FAIL,
            reference="DASH-IF IOP for ATSC3 Sec 5.4.3: Audio language shall be signaled",
            detail="No audio AdaptationSet found",
        )
    lang = audio_sets[0].get("lang")
    ok = lang is not None and len(lang.strip()) > 0
    return ValidationResult(
        id="ATSC-5.4.3",
        name="Audio language specified [Sec 5.4.3]",
        status=RuleStatus.PASS if ok else RuleStatus.FAIL,
        value=lang,
        reference="DASH-IF IOP for ATSC3 Sec 5.4.3: Audio language shall be signaled",
    )


@register_rule(
    id="ATSC-5.5.1",
    name="Caption AdaptationSet present [Sec 5.5]",
    category=CAT,
    reference="DASH-IF IOP for ATSC3 Sec 5.5: Caption/subtitle tracks expected per A/343",
)
def check_caption_present(mpd, segments=None, init_data=None):
    text_sets = mpd.xpath(
        "//mpd:AdaptationSet[@contentType='text']"
    )
    count = len(text_sets)
    ok = count > 0
    return ValidationResult(
        id="ATSC-5.5.1",
        name="Caption AdaptationSet present [Sec 5.5]",
        status=RuleStatus.PASS if ok else RuleStatus.WARN,
        value=f"{count} caption track(s)",
        reference="DASH-IF IOP for ATSC3 Sec 5.5: Caption/subtitle tracks expected per A/343",
    )


@register_rule(
    id="ATSC-5.5.3a",
    name="IMSC1/TTML caption format [A/343 Sec 5]",
    category=CAT,
    reference="A/343: Captions shall use IMSC1 Text Profile (stpp.ttml.im1t)",
)
def check_caption_format(mpd, segments=None, init_data=None):
    text_sets = mpd.xpath(
        "//mpd:AdaptationSet[@contentType='text']"
    )
    if not text_sets:
        return ValidationResult(
            id="ATSC-5.5.3a",
            name="IMSC1/TTML caption format [A/343 Sec 5]",
            status=RuleStatus.WARN,
            reference="A/343: Captions shall use IMSC1 Text Profile (stpp.ttml.im1t)",
            detail="No text AdaptationSet found",
        )
    codecs = [t.get("codecs", "") for t in text_sets]
    ok = any("stpp" in c and "ttml" in c for c in codecs)
    return ValidationResult(
        id="ATSC-5.5.3a",
        name="IMSC1/TTML caption format [A/343 Sec 5]",
        status=RuleStatus.PASS if ok else RuleStatus.FAIL,
        value=codecs[0] if codecs else None,
        reference="A/343: Captions shall use IMSC1 Text Profile (stpp.ttml.im1t)",
    )


@register_rule(
    id="ATSC-5.5.3d",
    name="Multiple caption languages [Sec 5.5.3]",
    category=CAT,
    reference="A/343: Multiple caption languages should be supported",
)
def check_caption_languages(mpd, segments=None, init_data=None):
    text_sets = mpd.xpath(
        "//mpd:AdaptationSet[@contentType='text']"
    )
    langs = [t.get("lang", "unknown") for t in text_sets]
    unique = set(langs)
    count = len(unique)
    ok = count >= 2
    return ValidationResult(
        id="ATSC-5.5.3d",
        name="Multiple caption languages [Sec 5.5.3]",
        status=RuleStatus.PASS if ok else RuleStatus.WARN,
        value=f"{count} languages ({', '.join(sorted(unique))})",
        reference="A/343: Multiple caption languages should be supported",
    )
