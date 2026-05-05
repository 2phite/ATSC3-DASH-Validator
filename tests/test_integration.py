"""Integration tests — end-to-end validation of known-good and known-bad MPDs."""

from pathlib import Path
from atsc3_validator.parser import MPDParser
from atsc3_validator.engine import run_validation
from atsc3_validator.models import RuleStatus
import atsc3_validator.rules  # noqa: F401

DATA_DIR = Path(__file__).parent / "data"


def _load(filename):
    data = (DATA_DIR / filename).read_bytes()
    return MPDParser.from_bytes(data, source=f"tests/data/{filename}")


def _result_map(report):
    """Return {rule_id: status} dict from a report."""
    return {
        r.id: r.status
        for cat in report.categories
        for r in cat.results
    }


# ---------------------------------------------------------------------------
# Good MPD — Yossi's manifest.mpd
# ---------------------------------------------------------------------------

class TestGoodMPD:
    def test_total_rule_count(self):
        report = run_validation(_load("manifest.mpd"))
        assert report.total >= 141

    def test_no_errors(self):
        report = run_validation(_load("manifest.mpd"))
        assert report.errors == 0

    def test_no_unexpected_failures(self):
        known_failures = {
            "MPD-MINUPDATEPERIOD-001",
            "SEG-TIMELINE-MANDATORY-001",
            "RATING-PLACEMENT-SINGLE-VIDEO-AS-001",
            "ROUTE-TOI-NUMBER-001",
        }
        report = run_validation(_load("manifest.mpd"))
        unexpected = [
            r.id for cat in report.categories
            for r in cat.results
            if r.status == RuleStatus.FAIL and r.id not in known_failures
        ]
        assert not unexpected, f"Unexpected failures: {unexpected}"

    def test_key_rules_pass(self):
        """Spot-check that important rules pass on the good MPD."""
        rm = _result_map(run_validation(_load("manifest.mpd")))
        for rule_id in [
            "DASH-MPD-001",          # well-formed XML
            "ATSC-3.1",              # ATSC3 profile
            "ATSC-4.2.1a",           # @type=dynamic
            "AC4-MIMETYPE-001",       # AC-4 mimeType
            "CC-CODECS-ISOBMFF-001",  # caption codecs
            "BASEURL-RELATIVE-001",   # no absolute BaseURL
            "XML-UTF8-001",           # UTF-8 encoding
        ]:
            assert rm.get(rule_id) == RuleStatus.PASS, (
                f"Expected {rule_id} to PASS, got {rm.get(rule_id)}"
            )

    def test_categories_present(self):
        report = run_validation(_load("manifest.mpd"))
        cat_names = {c.category for c in report.categories}
        assert "MPD Structure" in cat_names
        assert "ATSC3 Profile" in cat_names


# ---------------------------------------------------------------------------
# Bad MPD — intentionally broken
# ---------------------------------------------------------------------------

class TestBadMPD:
    def test_has_failures(self):
        report = run_validation(_load("manifest_bad.mpd"))
        assert report.failed > 0

    def test_no_errors(self):
        report = run_validation(_load("manifest_bad.mpd"))
        assert report.errors == 0

    def test_expected_failures_present(self):
        expected = {
            "DASH-MPD-012",   # missing @availabilityStartTime
            "ATSC-3.1",       # missing ATSC profile
            "ATSC-4.3.1a",    # missing @minimumUpdatePeriod
        }
        report = run_validation(_load("manifest_bad.mpd"))
        failed_ids = {
            r.id for cat in report.categories
            for r in cat.results if r.status == RuleStatus.FAIL
        }
        missing = expected - failed_ids
        assert not missing, f"Expected these to fail: {missing}"

    def test_still_has_passes(self):
        report = run_validation(_load("manifest_bad.mpd"))
        assert report.passed > 0

    def test_math_adds_up(self):
        report = run_validation(_load("manifest_bad.mpd"))
        assert report.total == (
            report.passed + report.failed + report.warnings + report.errors
        )
