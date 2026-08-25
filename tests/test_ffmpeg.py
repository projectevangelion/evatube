import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
"""Tests for FFmpeg processor detection and commands."""

import unittest
import os
import tempfile
import subprocess
from evatube.processors.ffmpeg import FFmpegProcessor


class TestFFmpeg(unittest.TestCase):

    def setUp(self):
        self.processor = FFmpegProcessor()

    def test_ffmpeg_availability(self):
        self.assertTrue(self.processor.is_available)

    def test_ffmpeg_audio_generation_and_muxing(self):
        if not self.processor.is_available:
            self.skipTest("FFmpeg not installed")

        with tempfile.TemporaryDirectory() as tmpdir:
            v_file = os.path.join(tmpdir, "test_video.mp4")
            a_file = os.path.join(tmpdir, "test_audio.m4a")
            out_file = os.path.join(tmpdir, "merged.mp4")

            # Generate synthetic 1-second silent video
            subprocess.run([
                self.processor.ffmpeg_path, "-y",
                "-f", "lavfi", "-i", "color=c=black:s=320x240:d=1",
                "-c:v", "libx264", v_file
            ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)

            # Generate synthetic 1-second sine wave audio
            subprocess.run([
                self.processor.ffmpeg_path, "-y",
                "-f", "lavfi", "-i", "sine=f=440:d=1",
                "-c:a", "aac", a_file
            ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)

            self.assertTrue(os.path.exists(v_file))
            self.assertTrue(os.path.exists(a_file))

            # Test lossless muxing
            self.processor.merge_audio_video(v_file, a_file, out_file, delete_sources=False)
            self.assertTrue(os.path.exists(out_file))
            self.assertGreater(os.path.getsize(out_file), 0)


if __name__ == "__main__":
    unittest.main()
