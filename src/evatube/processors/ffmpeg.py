"""FFmpeg media post-processing, stream muxing, and format conversion."""

import os
import shutil
import subprocess
from typing import Optional
from ..utils.errors import PostProcessorError


class FFmpegProcessor:
    """Wrapper around FFmpeg command-line executable."""

    def __init__(self, ffmpeg_path: Optional[str] = None):
        self.ffmpeg_path = ffmpeg_path or shutil.which("ffmpeg") or "/usr/bin/ffmpeg"
        self._available = bool(shutil.which(self.ffmpeg_path) or os.path.exists(self.ffmpeg_path))

    @property
    def is_available(self) -> bool:
        return self._available

    def _run_cmd(self, cmd: list[str], description: str) -> None:
        """Run FFmpeg command and raise PostProcessorError on failure."""
        if not self.is_available:
            raise PostProcessorError(
                "FFmpeg is not installed or not found on PATH. "
                "Please install FFmpeg to enable media merging and conversion."
            )

        try:
            result = subprocess.run(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                check=False
            )
            if result.returncode != 0:
                raise PostProcessorError(
                    f"FFmpeg {description} failed (code {result.returncode}):\n{result.stderr[-500:]}"
                )
        except FileNotFoundError as e:
            raise PostProcessorError(f"FFmpeg executable not found at '{self.ffmpeg_path}'") from e

    def merge_audio_video(self, video_path: str, audio_path: str, output_path: str, delete_sources: bool = True) -> str:
        """
        Losslessly merges separated video and audio streams without re-encoding (-c copy).
        """
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
        temp_out = f"{output_path}.temp_merge.mp4" if not output_path.endswith(".mkv") else f"{output_path}.temp_merge.mkv"

        cmd = [
            self.ffmpeg_path,
            "-y",
            "-i", video_path,
            "-i", audio_path,
            "-c:v", "copy",
            "-c:a", "copy",
            "-map", "0:v:0",
            "-map", "1:a:0",
            "-movflags", "+faststart",
            temp_out
        ]

        self._run_cmd(cmd, "stream muxing")

        # Replace final file
        if os.path.exists(output_path):
            os.remove(output_path)
        os.rename(temp_out, output_path)

        if delete_sources:
            if os.path.exists(video_path):
                os.remove(video_path)
            if os.path.exists(audio_path):
                os.remove(audio_path)

        return output_path

    def extract_audio(
        self,
        input_path: str,
        output_path: str,
        audio_format: str = "mp3",
        bitrate: str = "192k",
        delete_source: bool = False
    ) -> str:
        """
        Extracts and transcodes audio to mp3, aac, flac, wav, or opus.
        """
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)
        temp_out = f"{output_path}.temp_audio.{audio_format}"

        codec_map = {
            "mp3": "libmp3lame",
            "m4a": "aac",
            "aac": "aac",
            "flac": "flac",
            "wav": "pcm_s16le",
            "opus": "libopus",
            "ogg": "libvorbis"
        }

        codec = codec_map.get(audio_format.lower(), "libmp3lame")
        cmd = [
            self.ffmpeg_path,
            "-y",
            "-i", input_path,
            "-vn",
            "-c:a", codec,
        ]

        if audio_format.lower() not in ("flac", "wav"):
            cmd.extend(["-b:a", bitrate])

        cmd.append(temp_out)
        self._run_cmd(cmd, "audio extraction")

        if os.path.exists(output_path):
            os.remove(output_path)
        os.rename(temp_out, output_path)

        if delete_source and os.path.exists(input_path):
            os.remove(input_path)

        return output_path

    def embed_thumbnail(self, media_path: str, thumb_path: str, output_path: str) -> str:
        """Embed thumbnail cover image into media file."""
        if not os.path.exists(thumb_path) or not os.path.exists(media_path):
            return media_path

        temp_out = f"{output_path}.temp_thumb{os.path.splitext(output_path)[1]}"
        cmd = [
            self.ffmpeg_path,
            "-y",
            "-i", media_path,
            "-i", thumb_path,
            "-map", "0",
            "-map", "1",
            "-c", "copy",
            "-disposition:v:1", "attached_pic",
            temp_out
        ]

        try:
            self._run_cmd(cmd, "thumbnail embedding")
            if os.path.exists(output_path):
                os.remove(output_path)
            os.rename(temp_out, output_path)
            return output_path
        except Exception:
            # Fallback gracefully if format doesn't support attached_pic
            return media_path
