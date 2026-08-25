"""Extractor for direct media URLs (.mp4, .webm, .m3u8, .mp3, etc.)."""

import os
import urllib.parse
from .base import BaseExtractor
from ..models import MediaInfo, MediaFormat


class DirectLinkIE(BaseExtractor):
    """Handles direct audio and video file URLs."""

    _VALID_URL = r"^https?://[^\s]+\.(mp4|webm|mkv|mov|avi|flv|mp3|m4a|aac|flac|wav|ogg|m3u8)(\?[^\s]*)?$"
    IE_NAME = "direct"
    IE_DESC = "Direct Media File / Stream URL"

    def _real_extract(self, url: str) -> MediaInfo:
        parsed = urllib.parse.urlparse(url)
        path = parsed.path
        filename = os.path.basename(path)
        title, ext = os.path.splitext(filename)
        ext = ext.lstrip(".").lower() or "mp4"

        is_m3u8 = ext == "m3u8"
        protocol = "m3u8" if is_m3u8 else "http"
        is_audio = ext in ("mp3", "m4a", "aac", "flac", "wav", "ogg")

        fmt = MediaFormat(
            format_id="direct_stream",
            url=url,
            ext=ext if not is_m3u8 else "mp4",
            protocol=protocol,
            vcodec="none" if is_audio else "h264",
            acodec="aac" if is_audio else "aac",
            preference=10,
            format_note="Direct File Stream"
        )

        return MediaInfo(
            id=title or "direct_media",
            title=title or "Direct Media",
            webpage_url=url,
            extractor=self.IE_NAME,
            formats=[fmt]
        )
