"""Universal YouTube extractor supporting videos, shorts, music, and embeds."""

import json
import re
import urllib.parse
from typing import Any, Dict, List, Optional, Tuple
from .base import BaseExtractor
from ..models import MediaInfo, MediaFormat
from ..utils.errors import ExtractorError


class YouTubeIE(BaseExtractor):
    """Universal Extractor for YouTube videos, Shorts, Music, and embeds."""

    _VALID_URL = (
        r"^(?:https?://)?(?:www\.|m\.|music\.)?(?:youtube\.com/(?:watch\?.*?v=|embed/|v/|shorts/|live/)|youtu\.be/)"
        r"(?P<id>[a-zA-Z0-9_-]{11})"
    )
    IE_NAME = "youtube"
    IE_DESC = "YouTube Videos, Shorts, and Music"

    INNERTUBE_URL = "https://www.youtube.com/youtubei/v1/player?prettyPrint=false"

    DEFAULT_UA = (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 15_7_3) AppleWebKit/605.1.15 "
        "(KHTML, like Gecko) Version/26.0 Safari/605.1.15"
    )

    def _extract_video_id(self, url: str) -> str:
        match = re.search(self._VALID_URL, url)
        if match:
            return match.group("id")
        raise ExtractorError(f"Could not extract YouTube video ID from {url}")

    def _extract_page_context(self, video_id: str) -> Tuple[Optional[str], int, Optional[str]]:
        """Fetch watch page to extract visitor data, signature timestamp, and player JS."""
        clean_url = f"https://www.youtube.com/watch?v={video_id}"
        visitor_data = None
        sts = 20683  # Modern fallback timestamp
        title = None

        try:
            page_html = self._download_webpage(clean_url)
            
            # Extract visitorData
            v_match = re.search(r'"visitorData":\s*"([^"]+)"', page_html)
            if v_match:
                visitor_data = v_match.group(1)

            # Extract signatureTimestamp (sts)
            sts_match = re.search(r'"signatureTimestamp":\s*(\d+)', page_html)
            if sts_match:
                sts = int(sts_match.group(1))

            # Extract title fallback
            t_match = re.search(r'<title>(.*?)</title>', page_html)
            if t_match:
                title = t_match.group(1).replace(" - YouTube", "").strip()

        except Exception:
            pass

        return visitor_data, sts, title

    def _build_client_configs(self, visitor_data: Optional[str], sts: int) -> List[Dict[str, Any]]:
        """Construct multi-tier Innertube client contexts."""
        return [
            # 1. VisionOS Client (Primary: Direct unthrottled streams)
            {
                "name": "VISIONOS",
                "client_name_hdr": "101",
                "client_ver_hdr": "1.02",
                "user_agent": self.DEFAULT_UA,
                "context": {
                    "client": {
                        "clientName": "VISIONOS",
                        "clientVersion": "1.02",
                        "deviceMake": "Apple",
                        "deviceModel": "RealityDevice17,1",
                        "userAgent": self.DEFAULT_UA,
                        "osName": "visionOS",
                        "osVersion": "26.5.23O471",
                        "hl": "en",
                        "timeZone": "UTC",
                        "utcOffsetMinutes": 0,
                        **({"visitorData": visitor_data} if visitor_data else {})
                    }
                }
            },
            # 2. iOS Client (Secondary: HLS master streams & mobile adaptive)
            {
                "name": "IOS",
                "client_name_hdr": "5",
                "client_ver_hdr": "21.26.4",
                "user_agent": "com.google.ios.youtube/21.26.4 (iPhone16,2; U; CPU iOS 18_3_2 like Mac OS X;)",
                "context": {
                    "client": {
                        "clientName": "IOS",
                        "clientVersion": "21.26.4",
                        "deviceMake": "Apple",
                        "deviceModel": "iPhone16,2",
                        "userAgent": "com.google.ios.youtube/21.26.4 (iPhone16,2; U; CPU iOS 18_3_2 like Mac OS X;)",
                        "osName": "iPhone",
                        "osVersion": "18.3.2.22D82",
                        "hl": "en",
                        **({"visitorData": visitor_data} if visitor_data else {})
                    }
                }
            },
            # 3. Web Embedded Client (Fallback for age-restricted / embed-only content)
            {
                "name": "WEB_EMBEDDED",
                "client_name_hdr": "56",
                "client_ver_hdr": "2.20260708.00.00",
                "user_agent": self.DEFAULT_UA,
                "context": {
                    "client": {
                        "clientName": "WEB_EMBEDDED_PLAYER",
                        "clientVersion": "2.20260708.00.00",
                        "hl": "en",
                        **({"visitorData": visitor_data} if visitor_data else {})
                    },
                    "thirdParty": {
                        "embedUrl": "https://www.google.com"
                    }
                }
            },
            # 4. Android Client (Fallback for progressive standard formats)
            {
                "name": "ANDROID",
                "client_name_hdr": "3",
                "client_ver_hdr": "21.26.364",
                "user_agent": "com.google.android.youtube/21.26.364 (Linux; U; Android 11) gzip",
                "context": {
                    "client": {
                        "clientName": "ANDROID",
                        "clientVersion": "21.26.364",
                        "androidSdkVersion": 30,
                        "userAgent": "com.google.android.youtube/21.26.364 (Linux; U; Android 11) gzip",
                        "osName": "Android",
                        "osVersion": "11",
                        "hl": "en",
                        **({"visitorData": visitor_data} if visitor_data else {})
                    }
                }
            }
        ]

    def _fetch_player_data(self, video_id: str) -> Tuple[Dict[str, Any], str, Optional[str]]:
        """Queries Innertube client endpoints with automatic profile fallback."""
        visitor_data, sts, fallback_title = self._extract_page_context(video_id)
        client_configs = self._build_client_configs(visitor_data, sts)

        last_data = {}
        used_ua = self.DEFAULT_UA

        for cfg in client_configs:
            ua = cfg["user_agent"]
            payload = {
                "context": cfg["context"],
                "videoId": video_id,
                "playbackContext": {
                    "contentPlaybackContext": {
                        "html5Preference": "HTML5_PREF_WANTS",
                        "signatureTimestamp": sts
                    }
                },
                "contentCheckOk": True,
                "racyCheckOk": True
            }

            headers = {
                "Content-Type": "application/json",
                "X-Youtube-Client-Name": cfg["client_name_hdr"],
                "X-Youtube-Client-Version": cfg["client_ver_hdr"],
                "Origin": "https://www.youtube.com",
                "User-Agent": ua
            }
            if visitor_data:
                headers["X-Goog-Visitor-Id"] = visitor_data

            try:
                resp = self.client.post(self.INNERTUBE_URL, headers=headers, data=json.dumps(payload))
                data = resp.json()
                status = data.get("playabilityStatus", {}).get("status")
                sd = data.get("streamingData", {})
                
                # Check if we got valid playable formats
                has_formats = bool(sd.get("formats") or sd.get("adaptiveFormats") or sd.get("hlsManifestUrl"))
                if status == "OK" and has_formats:
                    return data, ua, fallback_title
                
                last_data = data
                used_ua = ua
            except Exception:
                continue

        return last_data, used_ua, fallback_title

    def _real_extract(self, url: str) -> MediaInfo:
        video_id = self._extract_video_id(url)
        clean_url = f"https://www.youtube.com/watch?v={video_id}"

        data, used_ua, fallback_title = self._fetch_player_data(video_id)
        if not data:
            raise ExtractorError(f"Failed to fetch YouTube metadata for video ID {video_id}")

        playability = data.get("playabilityStatus", {})
        status = playability.get("status", "OK")
        if status not in ("OK", "LIVE_STREAM_OFFLINE"):
            reason = playability.get("reason") or playability.get("messages", ["Video unavailable"])[0]
            raise ExtractorError(f"YouTube error ({status}): {reason}")

        video_details = data.get("videoDetails", {})
        title = video_details.get("title") or fallback_title or f"YouTube Video {video_id}"
        uploader = video_details.get("author", "Unknown Channel")
        duration = float(video_details.get("lengthSeconds", 0)) or None
        view_count = int(video_details.get("viewCount", 0)) or None
        is_live = video_details.get("isLiveContent", False)

        thumbnails = video_details.get("thumbnail", {}).get("thumbnails", [])
        thumbnail_url = thumbnails[-1].get("url") if thumbnails else None

        streaming_data = data.get("streamingData", {})
        raw_formats = streaming_data.get("formats", []) + streaming_data.get("adaptiveFormats", [])
        hls_url = streaming_data.get("hlsManifestUrl")

        formats: List[MediaFormat] = []
        for raw in raw_formats:
            fmt_url = raw.get("url")

            # Handle signatureCipher query encoding if present
            if not fmt_url and ("signatureCipher" in raw or "cipher" in raw):
                cipher_str = raw.get("signatureCipher") or raw.get("cipher")
                params = urllib.parse.parse_qs(cipher_str)
                fmt_url = params.get("url", [None])[0]

            if not fmt_url:
                continue

            itag = str(raw.get("itag", ""))
            mime_type = raw.get("mimeType", "")

            # Determine container extension
            ext = "mp4"
            if "video/webm" in mime_type or "audio/webm" in mime_type:
                ext = "webm"
            elif "audio/mp4" in mime_type:
                ext = "m4a"

            # Parse codecs
            codecs_match = re.search(r'codecs="([^"]+)"', mime_type)
            codecs_str = codecs_match.group(1) if codecs_match else ""
            vcodec, acodec = None, None

            if "video" in mime_type:
                vcodec = codecs_str.split(",")[0] if codecs_str else "h264"
                if "," in codecs_str:
                    acodec = codecs_str.split(",")[1].strip()
            elif "audio" in mime_type:
                acodec = codecs_str or "opus"

            width = raw.get("width")
            height = raw.get("height")
            fps = raw.get("fps")
            bitrate = raw.get("bitrate", 0) // 1000 if raw.get("bitrate") else None
            filesize = int(raw.get("contentLength", 0)) or None
            quality_label = raw.get("qualityLabel") or (f"{height}p" if height else "audio")

            fmt_headers = {
                "User-Agent": used_ua
            }

            formats.append(MediaFormat(
                format_id=itag,
                url=fmt_url,
                ext=ext,
                width=width,
                height=height,
                fps=fps,
                vcodec=vcodec,
                acodec=acodec,
                bitrate=bitrate,
                filesize=filesize,
                protocol="http",
                http_headers=fmt_headers,
                format_note=f"{quality_label} ({ext})"
            ))

        # Add HLS master playlist stream if available
        if hls_url:
            formats.append(MediaFormat(
                format_id="hls_live",
                url=hls_url,
                ext="mp4",
                protocol="m3u8",
                http_headers={"User-Agent": used_ua},
                format_note="HLS Master Adaptive Stream",
                preference=-1
            ))

        if not formats:
            raise ExtractorError(f"No direct stream URLs could be extracted for video {video_id}.")

        return MediaInfo(
            id=video_id,
            title=title,
            webpage_url=clean_url,
            extractor=self.IE_NAME,
            description=video_details.get("shortDescription"),
            uploader=uploader,
            duration=duration,
            thumbnail=thumbnail_url,
            view_count=view_count,
            is_live=is_live,
            formats=formats,
            raw_data=data
        )
