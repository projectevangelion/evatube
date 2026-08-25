"""High-performance progressive HTTP chunked range downloader with resume support."""

import os
from typing import Optional
from .base import BaseDownloader, ProgressCallback
from ..models import MediaFormat
from ..utils.errors import DownloadError
from ..utils.progress import ProgressBar


class HTTPDownloader(BaseDownloader):
    """
    Downloads media files using chunked byte-range requests to bypass server throttling
    and maximize throughput.
    """

    DEFAULT_CHUNK_SIZE = 2 * 1024 * 1024  # 2 MiB chunks

    def download(
        self,
        format_info: MediaFormat,
        output_filepath: str,
        progress_callback: Optional[ProgressCallback] = None,
    ) -> str:
        url = format_info.url
        base_headers = dict(format_info.http_headers)

        os.makedirs(os.path.dirname(os.path.abspath(output_filepath)), exist_ok=True)
        part_filepath = self._get_temp_filename(output_filepath)

        # 1. Determine total file size
        total_size = format_info.filesize
        if not total_size or total_size <= 0:
            # Query server with a 0-1 byte range to inspect Content-Range / Content-Length
            probe_headers = dict(base_headers)
            probe_headers["Range"] = "bytes=0-1"
            try:
                probe_resp = self.client.get(url, headers=probe_headers, stream=True)
                cr = probe_resp.headers.get("content-range")
                if cr and "/" in cr:
                    total_size = int(cr.split("/")[-1])
                else:
                    cl = probe_resp.headers.get("content-length")
                    if cl and cl.isdigit():
                        total_size = int(cl)
                probe_resp.close()
            except Exception:
                total_size = None

        # 2. Check for existing partial file to resume
        downloaded = 0
        if os.path.exists(part_filepath):
            downloaded = os.path.getsize(part_filepath)
            if total_size and downloaded >= total_size:
                # Already fully downloaded
                if os.path.exists(output_filepath):
                    os.remove(output_filepath)
                os.rename(part_filepath, output_filepath)
                return output_filepath

        progress_bar = None
        if self.show_progress and not progress_callback:
            desc = os.path.basename(output_filepath)
            if len(desc) > 25:
                desc = desc[:22] + "..."
            progress_bar = ProgressBar(description=f"[HTTP] {desc}")
            if downloaded > 0:
                progress_bar.update(downloaded, total_size)

        try:
            # Strategy A: Chunked Byte-Range Downloading (Fast & Unthrottled)
            if total_size and total_size > 0:
                with open(part_filepath, "ab" if downloaded > 0 else "wb") as f_out:
                    while downloaded < total_size:
                        chunk_end = min(downloaded + self.DEFAULT_CHUNK_SIZE - 1, total_size - 1)
                        req_headers = dict(base_headers)
                        req_headers["Range"] = f"bytes={downloaded}-{chunk_end}"

                        resp = self.client.get(url, headers=req_headers)
                        f_out.write(resp.content)
                        downloaded += len(resp.content)

                        if progress_callback:
                            progress_callback(downloaded, total_size)
                        elif progress_bar:
                            progress_bar.update(downloaded, total_size)

            # Strategy B: Streaming Stream Fallback (for unknown length streams)
            else:
                req_headers = dict(base_headers)
                if downloaded > 0:
                    req_headers["Range"] = f"bytes={downloaded}-"

                resp = self.client.get(url, headers=req_headers, stream=True)
                with open(part_filepath, "ab" if downloaded > 0 else "wb") as f_out:
                    for chunk in resp.iter_content(chunk_size=128 * 1024):
                        if chunk:
                            f_out.write(chunk)
                            downloaded += len(chunk)
                            if progress_callback:
                                progress_callback(downloaded, total_size)
                            elif progress_bar:
                                progress_bar.update(downloaded, total_size)
                resp.close()

            if progress_bar:
                progress_bar.finish("Done!")

            # Rename .part to final destination
            if os.path.exists(output_filepath):
                os.remove(output_filepath)
            os.rename(part_filepath, output_filepath)

        except Exception as e:
            raise DownloadError(f"Download interrupted for {output_filepath}: {e}") from e

        return output_filepath
