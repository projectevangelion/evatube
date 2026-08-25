import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
"""Tests for MediaFormat and MediaInfo data models."""

import unittest
from evatube.models import MediaFormat, MediaInfo


class TestModels(unittest.TestCase):

    def test_media_format_properties(self):
        video_only = MediaFormat(format_id="1080p", url="https://example.com/v.mp4", vcodec="avc1", acodec="none", height=1080)
        self.assertTrue(video_only.is_video_only)
        self.assertFalse(video_only.is_audio_only)
        self.assertFalse(video_only.is_combined)

        audio_only = MediaFormat(format_id="audio", url="https://example.com/a.m4a", vcodec="none", acodec="aac", bitrate=128)
        self.assertTrue(audio_only.is_audio_only)
        self.assertFalse(audio_only.is_video_only)
        self.assertFalse(audio_only.is_combined)

        combined = MediaFormat(format_id="720p", url="https://example.com/c.mp4", vcodec="h264", acodec="aac", height=720)
        self.assertTrue(combined.is_combined)

    def test_format_selection(self):
        f_720_comb = MediaFormat(format_id="720p_comb", url="https://ex/720.mp4", height=720, vcodec="h264", acodec="aac", preference=1)
        f_1080_vid = MediaFormat(format_id="1080p_vid", url="https://ex/1080.mp4", height=1080, vcodec="h264", acodec="none", preference=2)
        f_audio = MediaFormat(format_id="audio_high", url="https://ex/audio.m4a", vcodec="none", acodec="aac", bitrate=160, preference=2)

        info = MediaInfo(
            id="test_video",
            title="Test Video",
            webpage_url="https://example.com",
            extractor="test",
            formats=[f_720_comb, f_1080_vid, f_audio]
        )

        # 'best' should pick 1080p video + best audio for muxing
        v_fmt, a_fmt = info.select_format("best")
        self.assertEqual(v_fmt.format_id, "1080p_vid")
        self.assertEqual(a_fmt.format_id, "audio_high")

        # 'audio' should return audio only
        v_fmt, a_fmt = info.select_format("audio")
        self.assertIsNone(v_fmt)
        self.assertEqual(a_fmt.format_id, "audio_high")


if __name__ == "__main__":
    unittest.main()
