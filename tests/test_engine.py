"""Smoke tests for the validation engine."""

from atsc3_validator.engine import run_validation
from atsc3_validator.models import RuleStatus
import atsc3_validator.rules  # noqa: F401


KNOWN_FIXTURE_FAILURES = {
    "MPD-MINUPDATEPERIOD-001",
    "SEG-TIMELINE-MANDATORY-001",
    "RATING-PLACEMENT-SINGLE-VIDEO-AS-001",
    "ROUTE-TOI-NUMBER-001",
}


def test_good_mpd_has_no_failures(good_mpd):
    """The known-good MPD should pass all currently implemented rules.

    KNOWN_FIXTURE_FAILURES are legitimate spec violations in the test MPD
    (Yossi's manifest). They are documented, not suppressed.
    """
    report = run_validation(good_mpd, url="tests/data/manifest.mpd")
    assert report.total > 0, "Expected at least one rule to run"
    unexpected = [
        r.id for cat in report.categories
        for r in cat.results
        if r.status == RuleStatus.FAIL and r.id not in KNOWN_FIXTURE_FAILURES
    ]
    assert not unexpected, (
        f"Unexpected failures: {unexpected}"
    )
    assert report.errors == 0, (
        f"Expected 0 errors, got {report.errors}: "
        + ", ".join(
            f"{r.id}: {r.detail}" for cat in report.categories
            for r in cat.results if r.status == RuleStatus.ERROR
        )
    )


def test_report_structure(good_mpd):
    """The report should have the expected structure."""
    report = run_validation(good_mpd)
    assert report.total == report.passed + report.failed + report.warnings + report.errors
    assert len(report.categories) > 0
    for cat in report.categories:
        assert len(cat.results) > 0
        for r in cat.results:
            assert r.id
            assert r.name
            assert r.reference
