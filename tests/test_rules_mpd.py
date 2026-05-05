"""Tests for MPD structure, XSD schema, and ATSC profile rules against a bad MPD."""

import pytest
from pathlib import Path
from atsc3_validator.parser import MPDParser
from atsc3_validator.engine import run_validation
from atsc3_validator.models import RuleStatus
import atsc3_validator.rules  # noqa: F401

DATA_DIR = Path(__file__).parent / "data"


@pytest.fixture
def bad_mpd():
    data = (DATA_DIR / "manifest_bad.mpd").read_bytes()
    return MPDParser.from_bytes(data, source="tests/data/manifest_bad.mpd")


EXPECTED_FAILURES = {
    # MPD Structure
    "DASH-MPD-012",   # missing @availabilityStartTime for dynamic
    "DASH-MPD-018",   # no @codecs
    "DASH-MPD-019",   # @startWithSAP=9 invalid
    # XSD Schema
    "XSD-MPD-002",    # @minBufferTime not valid duration
    "XSD-R1.0",       # dynamic without @availabilityStartTime
    "XSD-DUR-001",    # @timeShiftBufferDepth invalid
    "XSD-VALID",      # aggregate should fail
    # ATSC3 Profile
    "ATSC-3.1",       # missing ATSC profile URI
    "ATSC-3.2",       # missing broadcast profile
    "ATSC-4.2.1c",    # missing UTCTiming
    "ATSC-4.3.1a",    # missing @minimumUpdatePeriod
    "ATSC-5.4.1",     # no audio AdaptationSet
    "ATSC-5.4.4.2a",  # no AC-4 codec
    "ATSC-5.4.3",     # no audio language
}


def test_bad_mpd_has_expected_failures(bad_mpd):
    """The intentionally broken MPD should fail specific rules."""
    report = run_validation(bad_mpd)
    failed_ids = set()
    for cat in report.categories:
        for r in cat.results:
            if r.status == RuleStatus.FAIL:
                failed_ids.add(r.id)

    missing = EXPECTED_FAILURES - failed_ids
    assert not missing, (
        f"These rules should have FAILED but didn't: {missing}"
    )


def test_bad_mpd_has_some_passes(bad_mpd):
    """Even a bad MPD should pass some basic checks."""
    report = run_validation(bad_mpd)
    assert report.passed > 0, "Expected at least some rules to pass"


def test_bad_mpd_no_errors(bad_mpd):
    """No rule should crash (ERROR), even on a bad MPD."""
    report = run_validation(bad_mpd)
    errors = [
        f"{r.id}: {r.detail}"
        for cat in report.categories
        for r in cat.results
        if r.status == RuleStatus.ERROR
    ]
    assert not errors, f"Rules crashed: {errors}"
