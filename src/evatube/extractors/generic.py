"""Generic webpage video and audio scraper."""

import html
import json
import re
import urllib.parse
from .base import BaseExtractor
from ..models import MediaInfo, MediaFormat
from ..utils.errors import ExtractorError


class GenericIE(BaseExtractor):
    """Fallback extractor for generic HTML5 video, OpenGraph, and JSON-LD embeds."""

    _VALID_URL = r"^https?://[^\s]+"
    IE_NAME = "generic"
    IE_DESC = "Generic Webpage HTML5 / OpenGraph Scraper"

    def _real_extract(self, url: str) -> MediaInfo:
        page_html = self._download_webpage(url)

        # 1. Title extraction
        title = (
            self._html_search_meta(["og:title", "twitter:title"], page_html)
            or self._search_regex(r"<title>(.*?)</title>", page_html, "title", default="Unknown Media")
        )
        title = html.unescape(title).strip()

        # 2. Description & Thumbnail
        description = self._html_search_meta(["og:description", "description", "twitter:description"], page_html)
        thumbnail = self._html_search_meta(["og:image", "twitter:image"], page_html)
        uploader = self._html_search_meta(["author", "article:author", "og:site_name"], page_html)

        # 3. Find video formats
        formats = []
        found_urls = set()

        # Check OpenGraph video
        og_video = self._html_search_meta(
            ["og:video", "og:video:url", "og:video:secure_url", "twitter:player:stream"],
            page_html
        )
        if og_video:
            found_urls.add(og_video)

        # Check HTML5 <video src="..."> and <source src="...">
        video_srcs = re.findall(r'<(?:video|source)[^>]+src=["\']([^"\']+)["\']', page_html, re.IGNORECASE)
        for src in video_srcs:
            full_url = urllib.parse.urljoin(url, src)
            found_urls.add(full_url)

        # Check JSON-LD schema.org/VideoObject
        json_ld_matches = re.findall(
            r'<script[^>]+type=["\']application/ld\+json["\'][^>]*>(.*?)</script>',
            page_html,
            re.DOTALL | re.IGNORECASE
        )
        for jld in json_ld_matches:
            try:
                data = json.loads(jld.strip())
                items = data if isinstance(data, list) else [data]
                for item in items:
                    if isinstance(item, dict) and item.get("@type") in ("VideoObject", "AudioObject"):
                        title = item.get("name") or title
                        description = item.get("description") or description
                        content_url = item.get("contentUrl")
                        if content_url:
                            found_urls.add(content_url)
            except Exception:
                continue

        # Build MediaFormat objects
        for idx, media_url in enumerate(found_urls):
            # Clean url
            media_url = html.unescape(media_url)
            if media_url.startswith("//"):
                media_url = "https:" + media_url

            ext = "mp4"
            protocol = "http"
            if ".m3u8" in media_url:
                ext = "mp4"
                protocol = "m3u8"
            elif ".webm" in media_url:
                ext = "webm"
            elif ".mp3" in media_url:
                ext = "mp3"

            formats.append(MediaFormat(
                format_id=f"http_{idx + 1}",
                url=media_url,
                ext=ext,
                protocol=protocol,
                vcodec="h264" if ext != "mp3" else "none",
                acodec="aac" if ext != "mp3" else "mp3",
                format_note="HTML5 Embedded Stream"
            ))

        if not formats:
            raise ExtractorError(f"No HTML5 video, OpenGraph, or M3U8 streams found on {url}")

        video_id = re.sub(r'\W+', '_', url.split("?")[0])[-30:]

        return MediaInfo(
            id=video_id,
            title=title,
            webpage_url=url,
            extractor=self.IE_NAME,
            description=description,
            thumbnail=thumbnail,
            uploader=uploader,
            formats=formats
        )
