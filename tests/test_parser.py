"""Tests for MPDParser — xpath, attr, base_url, construction."""

import pytest
from atsc3_validator.parser import MPDParser

MINIMAL_MPD = (
    b'<?xml version="1.0" encoding="UTF-8"?>'
    b'<MPD xmlns="urn:mpeg:dash:schema:mpd:2011"'
    b' type="dynamic" profiles="a,b" minBufferTime="PT2S"/>'
)


class TestFromBytes:
    def test_parses_valid_xml(self):
        mpd = MPDParser.from_bytes(MINIMAL_MPD, source="test.mpd")
        assert mpd.root.tag.endswith("MPD")

    def test_stores_source(self):
        mpd = MPDParser.from_bytes(MINIMAL_MPD, source="test.mpd")
        assert mpd.source == "test.mpd"

    def test_stores_raw_bytes(self):
        mpd = MPDParser.from_bytes(MINIMAL_MPD)
        assert mpd.raw_bytes == MINIMAL_MPD

    def test_invalid_xml_raises(self):
        with pytest.raises(Exception):
            MPDParser.from_bytes(b"<not-xml")


class TestFromString:
    def test_parses_string(self):
        xml = MINIMAL_MPD.decode("utf-8")
        mpd = MPDParser.from_string(xml)
        assert mpd.root.tag.endswith("MPD")


class TestAttr:
    def test_returns_attribute(self):
        mpd = MPDParser.from_bytes(MINIMAL_MPD)
        assert mpd.attr("type") == "dynamic"

    def test_returns_none_for_missing(self):
        mpd = MPDParser.from_bytes(MINIMAL_MPD)
        assert mpd.attr("nonexistent") is None


class TestXpath:
    def test_finds_root(self):
        mpd = MPDParser.from_bytes(MINIMAL_MPD)
        results = mpd.xpath("//mpd:MPD")
        assert len(results) == 1

    def test_returns_empty_for_missing(self):
        mpd = MPDParser.from_bytes(MINIMAL_MPD)
        assert mpd.xpath("//mpd:Period") == []


class TestBaseUrl:
    def test_http_source_has_base_url(self):
        mpd = MPDParser.from_bytes(MINIMAL_MPD, source="http://example.com/path/manifest.mpd")
        assert mpd.base_url == "http://example.com/path/"

    def test_https_source_has_base_url(self):
        mpd = MPDParser.from_bytes(MINIMAL_MPD, source="https://cdn.example.com/live/out.mpd")
        assert mpd.base_url == "https://cdn.example.com/live/"

    def test_file_source_has_no_base_url(self):
        mpd = MPDParser.from_bytes(MINIMAL_MPD, source="manifest.mpd")
        assert mpd.base_url is None

    def test_no_source_has_no_base_url(self):
        mpd = MPDParser.from_bytes(MINIMAL_MPD)
        assert mpd.base_url is None


class TestTree:
    def test_tree_has_docinfo(self):
        mpd = MPDParser.from_bytes(MINIMAL_MPD)
        assert hasattr(mpd.tree, "docinfo")

    def test_docinfo_encoding(self):
        mpd = MPDParser.from_bytes(MINIMAL_MPD)
        assert mpd.tree.docinfo.encoding.upper() == "UTF-8"
