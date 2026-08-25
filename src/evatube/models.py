"""Data models for extracted media and formats."""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any
from .utils.sanitize import format_bytes


@dataclass
class MediaFormat:
    """Represents an individual audio, video, or combined stream."""
    format_id: str
    url: str
    ext: str = "mp4"
    width: Optional[int] = None
    height: Optional[int] = None
    vcodec: Optional[str] = None
    acodec: Optional[str] = None
    bitrate: Optional[int] = None  # in kbps
    filesize: Optional[int] = None  # in bytes
    protocol: str = "http"  # 'http', 'https', 'm3u8', 'm3u8_native', 'dash'
    http_headers: Dict[str, str] = field(default_factory=dict)
    format_note: Optional[str] = None
    preference: int = 0
    fps: Optional[float] = None

    @property
    def is_video_only(self) -> bool:
        return bool(self.vcodec and self.vcodec != "none" and (not self.acodec or self.acodec == "none"))

    @property
    def is_audio_only(self) -> bool:
        return bool(self.acodec and self.acodec != "none" and (not self.vcodec or self.vcodec == "none"))

    @property
    def is_combined(self) -> bool:
        has_v = bool(self.vcodec and self.vcodec != "none")
        has_a = bool(self.acodec and self.acodec != "none")
        return has_v and has_a

    @property
    def resolution_str(self) -> str:
        if self.width and self.height:
            return f"{self.width}x{self.height}"
        elif self.height:
            return f"{self.height}p"
        elif self.is_audio_only:
            return "audio only"
        return "unknown"

    def summary_line(self) -> str:
        """Format a single-line summary for format listing table."""
        res = self.resolution_str.ljust(12)
        ext = self.ext.ljust(6)
        vcode = (self.vcodec or "none").ljust(12)
        acode = (self.acodec or "none").ljust(12)
        size = format_bytes(self.filesize).rjust(10)
        note = f"[{self.format_note}]" if self.format_note else ""
        return f"{self.format_id.ljust(16)} {ext} {res} {vcode} {acode} {size} {note}"


@dataclass
class MediaInfo:
    """Represents extracted video/audio metadata and available formats."""
    id: str
    title: str
    webpage_url: str
    extractor: str
    formats: List[MediaFormat] = field(default_factory=list)
    description: Optional[str] = None
    uploader: Optional[str] = None
    duration: Optional[float] = None  # in seconds
    thumbnail: Optional[str] = None
    view_count: Optional[int] = None
    is_live: bool = False
    subtitles: Dict[str, Any] = field(default_factory=dict)
    raw_data: Dict[str, Any] = field(default_factory=dict)

    def best_combined_format(self) -> Optional[MediaFormat]:
        """Find the best format with both video and audio included."""
        combined = [f for f in self.formats if f.is_combined]
        if not combined:
            # Fallback to any format with video
            combined = [f for f in self.formats if not f.is_audio_only]
        if not combined:
            return self.formats[0] if self.formats else None
        
        # Sort by height, bitrate, preference
        return max(combined, key=lambda f: (f.preference, f.height or 0, f.bitrate or 0))

    def best_video_only_format(self) -> Optional[MediaFormat]:
        """Find highest quality video stream (e.g. 1080p/4K adaptive stream)."""
        video_streams = [f for f in self.formats if f.vcodec and f.vcodec != "none"]
        if not video_streams:
            return None
        return max(video_streams, key=lambda f: (f.preference, f.height or 0, f.bitrate or 0))

    def best_audio_only_format(self) -> Optional[MediaFormat]:
        """Find highest quality audio stream."""
        audio_streams = [f for f in self.formats if f.acodec and f.acodec != "none"]
        if not audio_streams:
            return None
        return max(audio_streams, key=lambda f: (f.preference, f.bitrate or 0))

    def select_format(self, format_spec: str = "best") -> tuple[Optional[MediaFormat], Optional[MediaFormat]]:
        """
        Select format(s) based on format specifier.
        Returns a tuple: (video_or_combined_format, separate_audio_format).
        If separate_audio_format is not None, both need to be downloaded and merged with FFmpeg.
        """
        if not self.formats:
            return None, None

        if format_spec in ("best", "b"):
            # If a high quality combined format exists, use it.
            best_comb = self.best_combined_format()
            best_vid = self.best_video_only_format()
            best_aud = self.best_audio_only_format()

            # If best video-only has higher resolution than best combined, pair with audio
            if best_vid and best_aud and (not best_comb or (best_vid.height or 0) > (best_comb.height or 0)):
                return best_vid, best_aud
            return best_comb or self.formats[0], None

        elif format_spec in ("audio", "bestaudio", "ba", "a"):
            return None, self.best_audio_only_format() or self.formats[0]

        elif format_spec in ("worst", "w"):
            return self.formats[0], None

        # Look up by explicit format_id (e.g. '137', '22', '1080p')
        for f in self.formats:
            if f.format_id == format_spec:
                if f.is_video_only:
                    return f, self.best_audio_only_format()
                return f, None

        # Fallback to best combined
        return self.best_combined_format() or self.formats[0], None
