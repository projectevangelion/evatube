import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
"""Unit tests for downloaders and playlist parsing."""

import unittest
from unittest.mock import MagicMock
from evatube.downloaders.hls import HLSDownloader
from evatube.downloaders.http import HTTPDownloader
from evatube.models import MediaFormat


class TestDownloaders(unittest.TestCase):

    def test_hls_parse_media_playlist(self):
        mock_client = MagicMock()
        mock_resp = MagicMock()
        mock_resp.text = "#EXTM3U\n#EXT-X-VERSION:3\n#EXTINF:10.0,\nsegment_0.ts\n#EXTINF:10.0,\nsegment_1.ts\n#EXT-X-ENDLIST"
        mock_client.get.return_value = mock_resp
        downloader = HLSDownloader(client=mock_client, show_progress=False)

        segments = downloader._parse_playlist("https://example.com/live/playlist.m3u8", {})
        self.assertEqual(len(segments), 2)
        self.assertEqual(segments[0], "https://example.com/live/segment_0.ts")
        self.assertEqual(segments[1], "https://example.com/live/segment_1.ts")

    def test_hls_parse_master_playlist(self):
        mock_client = MagicMock()
        master_resp = MagicMock()
        master_resp.text = "#EXTM3U\n#EXT-X-STREAM-INF:BANDWIDTH=1280000,RESOLUTION=1280x720\n720p.m3u8"
        media_resp = MagicMock()
        media_resp.text = "#EXTM3U\n#EXTINF:5.0,\nchunk_0.ts"
        mock_client.get.side_effect = [master_resp, media_resp]
        downloader = HLSDownloader(client=mock_client, show_progress=False)

        segments = downloader._parse_playlist("https://example.com/master.m3u8", {})
        self.assertEqual(len(segments), 1)
        self.assertEqual(segments[0], "https://example.com/chunk_0.ts")

    def test_temp_filename_generation(self):
        downloader = HTTPDownloader(show_progress=False)
        self.assertEqual(downloader._get_temp_filename("/path/to/video.mp4"), "/path/to/video.mp4.part")


if __name__ == "__main__":
    unittest.main()
