import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
"""Tests for extractor routing and regex matching."""

import unittest
from evatube.extractors.registry import ExtractorRegistry
from evatube.extractors.direct import DirectLinkIE
from evatube.extractors.youtube import YouTubeIE
from evatube.extractors.soundcloud import SoundCloudIE
from evatube.extractors.generic import GenericIE


class TestExtractors(unittest.TestCase):

    def setUp(self):
        self.registry = ExtractorRegistry()

    def test_extractor_matching(self):
        # Direct links
        self.assertIsInstance(
            self.registry.find_extractor("https://example.com/video.mp4"),
            DirectLinkIE
        )
        self.assertIsInstance(
            self.registry.find_extractor("https://example.com/live/playlist.m3u8"),
            DirectLinkIE
        )

        # YouTube links
        self.assertIsInstance(
            self.registry.find_extractor("https://www.youtube.com/watch?v=dQw4w9WgXcQ"),
            YouTubeIE
        )
        self.assertIsInstance(
            self.registry.find_extractor("https://youtu.be/dQw4w9WgXcQ"),
            YouTubeIE
        )
        self.assertIsInstance(
            self.registry.find_extractor("https://www.youtube.com/shorts/abcdefghijk"),
            YouTubeIE
        )

        # SoundCloud links
        self.assertIsInstance(
            self.registry.find_extractor("https://soundcloud.com/artist-name/track-title"),
            SoundCloudIE
        )

        # Generic fallback
        self.assertIsInstance(
            self.registry.find_extractor("https://example.com/article-with-video"),
            GenericIE
        )


if __name__ == "__main__":
    unittest.main()
