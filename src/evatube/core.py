"""Central EvaTube engine coordinating extraction, downloading, and post-processing."""

import os
import sys
from typing import Any, Dict, List, Optional
from .models import MediaInfo, MediaFormat
from .network.client import NetworkClient
from .extractors.registry import ExtractorRegistry
from .downloaders.http import HTTPDownloader
from .downloaders.hls import HLSDownloader
from .processors.ffmpeg import FFmpegProcessor
from .utils.sanitize import sanitize_filename, format_bytes, format_duration
from .utils.errors import EvaTubeError, DownloadError


class EvaTube:
    """Main media extraction and downloading orchestrator."""

    def __init__(
        self,
        output_dir: str = "./downloads",
        timeout: int = 20,
        show_progress: bool = True,
        max_workers: int = 8,
        ffmpeg_path: Optional[str] = None
    ):
        self.output_dir = os.path.abspath(output_dir)
        self.show_progress = show_progress
        self.max_workers = max_workers

        self.client = NetworkClient(timeout=timeout)
        self.registry = ExtractorRegistry(self.client)
        self.http_downloader = HTTPDownloader(self.client, show_progress=show_progress)
        self.hls_downloader = HLSDownloader(self.client, show_progress=show_progress, max_workers=max_workers)
        self.ffmpeg = FFmpegProcessor(ffmpeg_path)

        os.makedirs(self.output_dir, exist_ok=True)

    def extract_info(self, url: str) -> MediaInfo:
        """Extract metadata and formats for a given URL without downloading."""
        extractor = self.registry.find_extractor(url)
        return extractor.extract(url)

    def print_info(self, info: MediaInfo) -> None:
        """Pretty print metadata and available formats."""
        print(f"\n=======================================================")
        print(f" Title:        {info.title}")
        print(f" Extractor:    {info.extractor}")
        print(f" Uploader:     {info.uploader or 'N/A'}")
        print(f" Duration:     {format_duration(info.duration)}")
        print(f" Formats Available: {len(info.formats)}")
        print(f"=======================================================\n")
        print(f"{'FORMAT ID'.ljust(16)} {'EXT'.ljust(6)} {'RESOLUTION'.ljust(12)} {'VCODEC'.ljust(12)} {'ACODEC'.ljust(12)} {'FILESIZE'.rjust(10)} NOTE")
        print("-" * 80)
        for fmt in info.formats:
            print(fmt.summary_line())
        print("-" * 80)

    def _get_downloader(self, format_info: MediaFormat):
        """Returns suitable downloader instance for a format's protocol."""
        if format_info.protocol == "m3u8":
            return self.hls_downloader
        return self.http_downloader

    def download(
        self,
        url: str,
        format_spec: str = "best",
        extract_audio: bool = False,
        audio_format: str = "mp3",
        embed_thumbnail: bool = False,
        output_template: Optional[str] = None
    ) -> str:
        """
        Download media from URL with format selection, muxing, and audio extraction.
        """
        info = self.extract_info(url)
        safe_title = sanitize_filename(info.title)

        if not info.formats:
            raise DownloadError(f"No downloadable formats found for {url}")

        # If audio extraction is requested, force best audio selection
        if extract_audio:
            format_spec = "bestaudio"

        video_fmt, audio_fmt = info.select_format(format_spec)

        if not video_fmt and not audio_fmt:
            raise DownloadError("Could not resolve requested format.")

        # Determine target filename
        if output_template:
            base_name = output_template.format(
                id=info.id,
                title=safe_title,
                uploader=sanitize_filename(info.uploader or "unknown"),
                ext=video_fmt.ext if video_fmt else audio_fmt.ext
            )
            target_path = os.path.join(self.output_dir, base_name)
        else:
            ext = "mp4" if video_fmt and not extract_audio else (video_fmt.ext if video_fmt else (audio_fmt.ext if audio_fmt else "mp4"))
            target_path = os.path.join(self.output_dir, f"{safe_title}.{ext}")

        print(f"[*] Target: {target_path}")

        # Case 1: Separate adaptive video and audio streams requiring FFmpeg muxing
        if video_fmt and audio_fmt:
            print(f"[*] Downloading adaptive video stream [{video_fmt.format_id}] and audio stream [{audio_fmt.format_id}]...")
            v_temp = os.path.join(self.output_dir, f"{safe_title}.video_temp.{video_fmt.ext}")
            a_temp = os.path.join(self.output_dir, f"{safe_title}.audio_temp.{audio_fmt.ext}")

            v_downloader = self._get_downloader(video_fmt)
            a_downloader = self._get_downloader(audio_fmt)

            v_downloader.download(video_fmt, v_temp)
            a_downloader.download(audio_fmt, a_temp)

            print(f"[*] Muxing video and audio with FFmpeg...")
            final_file = self.ffmpeg.merge_audio_video(v_temp, a_temp, target_path)

        # Case 2: Single stream (combined or audio-only)
        else:
            chosen_fmt = video_fmt or audio_fmt
            downloader = self._get_downloader(chosen_fmt)
            final_file = downloader.download(chosen_fmt, target_path)

        # Post-Processing: Audio Extraction / Transcoding
        if extract_audio:
            print(f"[*] Extracting audio to {audio_format.upper()}...")
            audio_target = os.path.splitext(final_file)[0] + f".{audio_format}"
            final_file = self.ffmpeg.extract_audio(
                final_file,
                audio_target,
                audio_format=audio_format,
                delete_source=(audio_target != final_file)
            )

        # Post-Processing: Thumbnail Embedding
        if embed_thumbnail and info.thumbnail:
            try:
                thumb_temp = os.path.join(self.output_dir, f"{safe_title}.thumb.jpg")
                thumb_resp = self.client.get(info.thumbnail)
                with open(thumb_temp, "wb") as tf:
                    tf.write(thumb_resp.content)
                final_file = self.ffmpeg.embed_thumbnail(final_file, thumb_temp, final_file)
                if os.path.exists(thumb_temp):
                    os.remove(thumb_temp)
            except Exception as e:
                print(f"[!] Warning: Could not embed thumbnail: {e}")

        print(f"\n[+] Successfully finished: {final_file}")
        return final_file
