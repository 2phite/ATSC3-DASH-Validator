import pytest
from pathlib import Path
from atsc3_validator.parser import MPDParser

DATA_DIR = Path(__file__).parent / "data"


@pytest.fixture
def good_mpd():
    """Load the known-good ATSC3 MPD for testing."""
    mpd_path = DATA_DIR / "manifest.mpd"
    data = mpd_path.read_bytes()
    return MPDParser.from_bytes(data, source="tests/data/manifest.mpd")
