"""SoundCloud track and audio extractor."""

import json
import re
from .base import BaseExtractor
from ..models import MediaInfo, MediaFormat
from ..utils.errors import ExtractorError


class SoundCloudIE(BaseExtractor):
    """Extractor for SoundCloud audio tracks."""

    _VALID_URL = r"^https?://(?:www\.|m\.)?soundcloud\.com/(?P<uploader>[\w\d-]+)/(?P<track>[\w\d-]+)"
    IE_NAME = "soundcloud"
    IE_DESC = "SoundCloud Audio Tracks"

    CLIENT_ID_FALLBACK = "a3e059563d7fd3372b49b37f00a00bcf"

    def _real_extract(self, url: str) -> MediaInfo:
        page_html = self._download_webpage(url)

        # Look for window.__sc_hydration in HTML
        hydration_match = re.search(r'window\.__sc_hydration\s*=\s*(\[.+?\]);</script>', page_html)
        track_data = None

        if hydration_match:
            try:
                hydration = json.loads(hydration_match.group(1))
                for item in hydration:
                    if item.get("hydratable") == "sound":
                        track_data = item.get("data", {})
                        break
            except Exception:
                pass

        if not track_data:
            # Fallback to OpenGraph / meta extraction
            title = self._html_search_meta(["og:title", "twitter:title"], page_html) or "SoundCloud Track"
            artist = self._html_search_meta(["twitter:audio:artist_name", "og:site_name"], page_html) or "SoundCloud Artist"
            image = self._html_search_meta(["og:image", "twitter:image"], page_html)
            
            # Find stream from twitter:player / og:video
            stream_url = self._html_search_meta(["twitter:player:stream"], page_html)
            if not stream_url:
                raise ExtractorError(f"Could not extract track metadata from SoundCloud URL: {url}")
            
            fmt = MediaFormat(
                format_id="http_mp3",
                url=stream_url,
                ext="mp3",
                acodec="mp3",
                vcodec="none",
                bitrate=128,
                format_note="MP3 Audio Stream"
            )
            return MediaInfo(
                id=url.split("/")[-1],
                title=title,
                uploader=artist,
                webpage_url=url,
                extractor=self.IE_NAME,
                thumbnail=image,
                formats=[fmt]
            )

        title = track_data.get("title", "SoundCloud Track")
        user = track_data.get("user", {}).get("username", "Unknown Artist")
        duration = float(track_data.get("duration", 0)) / 1000.0 if track_data.get("duration") else None
        artwork = track_data.get("artwork_url") or track_data.get("user", {}).get("avatar_url")
        if artwork and "large" in artwork:
            artwork = artwork.replace("large", "t500x500")

        # Resolve media transcoding streams
        media_transcodings = track_data.get("media", {}).get("transcodings", [])
        formats = []

        for idx, trans in enumerate(media_transcodings):
            stream_api_url = trans.get("url")
            protocol = trans.get("format", {}).get("protocol", "progressive")
            mime = trans.get("format", {}).get("mime_type", "audio/mpeg")
            
            if not stream_api_url:
                continue

            # Request the direct stream URL using client_id
            resolved_url = None
            try:
                auth_url = f"{stream_api_url}?client_id={self.CLIENT_ID_FALLBACK}"
                res_data = self.client.get_json(auth_url)
                resolved_url = res_data.get("url")
            except Exception:
                continue

            if not resolved_url:
                continue

            is_hls = "hls" in protocol or ".m3u8" in resolved_url
            ext = "mp3" if "mpeg" in mime else "aac" if "aac" in mime else "ogg"

            formats.append(MediaFormat(
                format_id=f"audio_{idx+1}",
                url=resolved_url,
                ext=ext,
                protocol="m3u8" if is_hls else "http",
                acodec=ext,
                vcodec="none",
                bitrate=128 if "mp3" in ext else 160,
                format_note=f"{protocol} ({ext})"
            ))

        if not formats:
            raise ExtractorError(f"No audio streams available for SoundCloud track {url}")

        return MediaInfo(
            id=str(track_data.get("id", url.split("/")[-1])),
            title=title,
            uploader=user,
            duration=duration,
            thumbnail=artwork,
            webpage_url=url,
            extractor=self.IE_NAME,
            description=track_data.get("description"),
            formats=formats,
            raw_data=track_data
        )
