"""Extractor Registry and URL Router."""

from typing import List, Type, Optional
from .base import BaseExtractor
from .direct import DirectLinkIE
from .youtube import YouTubeIE
from .soundcloud import SoundCloudIE
from .generic import GenericIE
from ..network.client import NetworkClient
from ..utils.errors import UnsupportedURLError


# Ordered list of extractor classes. GenericIE is always last as fallback.
EXTRACTOR_CLASSES: List[Type[BaseExtractor]] = [
    DirectLinkIE,
    YouTubeIE,
    SoundCloudIE,
    GenericIE,
]


class ExtractorRegistry:
    """Dispatches URLs to matching extractors."""

    def __init__(self, client: Optional[NetworkClient] = None):
        self.client = client or NetworkClient()
        self._extractors = [cls(self.client) for cls in EXTRACTOR_CLASSES]

    def find_extractor(self, url: str) -> BaseExtractor:
        """Find the best matching extractor for the provided URL."""
        for ie in self._extractors:
            if ie.suitable(url):
                return ie
        raise UnsupportedURLError(f"No extractor found for URL: {url}")

    def list_extractors(self) -> List[dict]:
        """Return list of supported extractor descriptions."""
        return [
            {"name": ie.IE_NAME, "description": ie.IE_DESC}
            for ie in self._extractors
        ]
