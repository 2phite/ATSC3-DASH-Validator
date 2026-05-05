from lxml import etree
from typing import Optional
import httpx

DASH_NS = "urn:mpeg:dash:schema:mpd:2011"
XSI_NS = "http://www.w3.org/2001/XMLSchema-instance"
XLINK_NS = "http://www.w3.org/1999/xlink"

NAMESPACES = {
    "mpd": DASH_NS,
    "xsi": XSI_NS,
    "xlink": XLINK_NS,
}


class MPDParser:
    """Parse an MPD document from a URL, file path, or raw XML string."""

    def __init__(self, tree: etree._ElementTree, raw_bytes: bytes, source: Optional[str] = None):
        self.tree = tree
        self.root = tree.getroot()
        self.raw_bytes = raw_bytes
        self.source = source

    @classmethod
    def from_bytes(cls, data: bytes, source: Optional[str] = None) -> "MPDParser":
        tree = etree.ElementTree(etree.fromstring(data))
        return cls(tree, data, source)

    @classmethod
    def from_string(cls, xml_string: str, source: Optional[str] = None) -> "MPDParser":
        return cls.from_bytes(xml_string.encode("utf-8"), source)

    @classmethod
    async def from_url(cls, url: str) -> "MPDParser":
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.get(url)
            resp.raise_for_status()
            return cls.from_bytes(resp.content, source=url)

    def xpath(self, expr: str) -> list:
        """Run an XPath query against the root element with DASH namespaces pre-mapped."""
        return self.root.xpath(expr, namespaces=NAMESPACES)

    def attr(self, name: str) -> Optional[str]:
        """Get an attribute from the MPD root element."""
        return self.root.get(name)

    @property
    def base_url(self) -> Optional[str]:
        """Derive the base URL for resolving relative segment paths."""
        if self.source and self.source.startswith("http"):
            return self.source.rsplit("/", 1)[0] + "/"
        return None
