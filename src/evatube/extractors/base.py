"""Base Extractor class for all media scrapers."""

import json
import re
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional
from ..models import MediaInfo, MediaFormat
from ..network.client import NetworkClient
from ..utils.errors import ExtractorError


class BaseExtractor(ABC):
    """Abstract base class for all platform extractors."""

    _VALID_URL: str = r""
    IE_NAME: str = "base"
    IE_DESC: str = "Base Extractor"

    def __init__(self, client: Optional[NetworkClient] = None):
        self.client = client or NetworkClient()

    @classmethod
    def suitable(cls, url: str) -> bool:
        """Check if this extractor handles the given URL pattern."""
        return bool(cls._VALID_URL and re.match(cls._VALID_URL, url, re.IGNORECASE))

    @abstractmethod
    def _real_extract(self, url: str) -> MediaInfo:
        """Platform-specific extraction logic. Must return a MediaInfo object."""
        pass

    def extract(self, url: str) -> MediaInfo:
        """Public extraction entrypoint wrapping real extract with error formatting."""
        try:
            return self._real_extract(url)
        except ExtractorError:
            raise
        except Exception as e:
            raise ExtractorError(f"[{self.IE_NAME}] Failed to extract '{url}': {e}") from e

    # --- Common Extraction Helper Methods ---

    def _download_webpage(self, url: str, headers: Optional[Dict[str, str]] = None) -> str:
        """Download webpage HTML."""
        return self.client.get_html(url, headers=headers)

    def _download_json(self, url: str, headers: Optional[Dict[str, str]] = None) -> Any:
        """Download and parse JSON from URL."""
        return self.client.get_json(url, headers=headers)

    def _search_regex(
        self,
        pattern: str | List[str],
        string: str,
        name: str = "value",
        default: Any = None,
        flags: int = 0,
        group: int | str = 1,
    ) -> Optional[str]:
        """Search a regex pattern (or list of alternative patterns) in string."""
        patterns = [pattern] if isinstance(pattern, str) else pattern
        for pat in patterns:
            m = re.search(pat, string, flags)
            if m:
                try:
                    return m.group(group)
                except IndexError:
                    return m.group(0)

        if default is not None:
            return default
        return None

    def _html_search_meta(self, names: str | List[str], html: str, default: Optional[str] = None) -> Optional[str]:
        """Search standard HTML meta tags (<meta property="..." content="...">)."""
        name_list = [names] if isinstance(names, str) else names
        for name in name_list:
            # Check property=... or name=...
            pattern = rf'<meta\s+(?:property|name)=["\']{re.escape(name)}["\']\s+content=["\'](.*?)["\']'
            match = re.search(pattern, html, re.IGNORECASE)
            if not match:
                # Reverse attribute order: content="..." property="..."
                pattern = rf'<meta\s+content=["\'](.*?)["\']\s+(?:property|name)=["\']{re.escape(name)}["\']'
                match = re.search(pattern, html, re.IGNORECASE)
            if match:
                return match.group(1).strip()
        return default

    def _parse_json(self, json_str: str, name: str = "JSON data") -> Any:
        """Safely parse JSON string."""
        try:
            return json.loads(json_str)
        except Exception as e:
            raise ExtractorError(f"Failed to parse {name}: {e}")
