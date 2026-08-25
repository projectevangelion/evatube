"""Native multi-threaded HLS (.m3u8) stream downloader."""

import os
import urllib.parse
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import List, Optional
from .base import BaseDownloader, ProgressCallback
from ..models import MediaFormat
from ..utils.errors import DownloadError
from ..utils.progress import ProgressBar


class HLSDownloader(BaseDownloader):
    """Downloads HLS streams by resolving M3U8 playlists and fetching TS fragments in parallel."""

    def __init__(self, client=None, show_progress: bool = True, max_workers: int = 8):
        super().__init__(client=client, show_progress=show_progress)
        self.max_workers = max_workers

    def _parse_playlist(self, m3u8_url: str, headers: dict) -> List[str]:
        """Fetch and parse M3U8 playlist. Recursively resolves master playlists."""
        resp = self.client.get(m3u8_url, headers=headers)
        lines = [line.strip() for line in resp.text.splitlines() if line.strip()]

        # Check if master playlist
        if any(line.startswith("#EXT-X-STREAM-INF") for line in lines):
            # Find best stream entry
            best_sub_url = None
            for idx, line in enumerate(lines):
                if line.startswith("#EXT-X-STREAM-INF") and idx + 1 < len(lines):
                    sub_path = lines[idx + 1]
                    best_sub_url = urllib.parse.urljoin(m3u8_url, sub_path)
            if best_sub_url:
                return self._parse_playlist(best_sub_url, headers)

        # Parse media segments
        segments = []
        for line in lines:
            if line and not line.startswith("#"):
                seg_url = urllib.parse.urljoin(m3u8_url, line)
                segments.append(seg_url)

        return segments

    def download(
        self,
        format_info: MediaFormat,
        output_filepath: str,
        progress_callback: Optional[ProgressCallback] = None,
    ) -> str:
        url = format_info.url
        headers = dict(format_info.http_headers)

        os.makedirs(os.path.dirname(os.path.abspath(output_filepath)), exist_ok=True)
        part_filepath = self._get_temp_filename(output_filepath)

        segments = self._parse_playlist(url, headers)
        if not segments:
            raise DownloadError(f"No media segments found in HLS playlist: {url}")

        total_segments = len(segments)
        downloaded_chunks = {}

        progress_bar = None
        if self.show_progress and not progress_callback:
            desc = os.path.basename(output_filepath)
            if len(desc) > 25:
                desc = desc[:22] + "..."
            progress_bar = ProgressBar(description=f"[HLS] {desc}")

        def fetch_segment(index: int, seg_url: str):
            res = self.client.get(seg_url, headers=headers)
            return index, res.content

        completed_count = 0
        total_downloaded_bytes = 0

        try:
            with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
                future_map = {
                    executor.submit(fetch_segment, idx, seg_url): idx
                    for idx, seg_url in enumerate(segments)
                }

                for future in as_completed(future_map):
                    idx, content = future.result()
                    downloaded_chunks[idx] = content
                    completed_count += 1
                    total_downloaded_bytes += len(content)

                    if progress_callback:
                        progress_callback(completed_count, total_segments)
                    elif progress_bar:
                        progress_bar.update(completed_count, total_segments)

            if progress_bar:
                progress_bar.finish(f"Done! ({total_segments} segments)")

            # Assemble fragments sequentially
            with open(part_filepath, "wb") as f_out:
                for idx in range(total_segments):
                    f_out.write(downloaded_chunks[idx])

            if os.path.exists(output_filepath):
                os.remove(output_filepath)
            os.rename(part_filepath, output_filepath)

        except Exception as e:
            raise DownloadError(f"HLS download failed for {output_filepath}: {e}") from e

        return output_filepath
