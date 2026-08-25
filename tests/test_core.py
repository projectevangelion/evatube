import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
"""Unit tests for EvaTube core engine."""

import unittest
import tempfile
from evatube.core import EvaTube
from evatube.models import MediaInfo, MediaFormat
from evatube.utils.errors import DownloadError


class TestCoreEngine(unittest.TestCase):

    def test_core_initialization(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            app = EvaTube(output_dir=tmpdir, timeout=15, show_progress=False)
            self.assertTrue(os.path.exists(tmpdir))
            self.assertEqual(app.output_dir, os.path.abspath(tmpdir))
            self.assertFalse(app.show_progress)

    def test_download_empty_formats_raises_error(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            app = EvaTube(output_dir=tmpdir, show_progress=False)
            empty_info = MediaInfo(
                id="empty",
                title="Empty Video",
                webpage_url="https://example.com",
                extractor="test",
                formats=[]
            )
            app.extract_info = lambda url: empty_info
            with self.assertRaises(DownloadError):
                app.download("https://example.com/test")


if __name__ == "__main__":
    unittest.main()
