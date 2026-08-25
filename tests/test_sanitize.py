import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
"""Tests for sanitization and formatting utilities."""

import unittest
from evatube.utils.sanitize import sanitize_filename, format_bytes, format_duration


class TestSanitize(unittest.TestCase):

    def test_sanitize_filename(self):
        self.assertEqual(sanitize_filename("Normal Title"), "Normal Title")
        self.assertEqual(sanitize_filename("Bad / File: Name *? <|>"), "Bad _ File_ Name _ _")
        self.assertEqual(sanitize_filename("CON.mp4"), "_CON.mp4")
        self.assertEqual(sanitize_filename(""), "download")

    def test_format_bytes(self):
        self.assertEqual(format_bytes(500), "500.00 B")
        self.assertEqual(format_bytes(1024 * 1024), "1.00 MiB")
        self.assertEqual(format_bytes(1024 * 1024 * 1024 * 2.5), "2.50 GiB")
        self.assertEqual(format_bytes(None), "N/A")

    def test_format_duration(self):
        self.assertEqual(format_duration(45), "00:45")
        self.assertEqual(format_duration(125), "02:05")
        self.assertEqual(format_duration(3665), "01:01:05")
        self.assertEqual(format_duration(None), "N/A")


if __name__ == "__main__":
    unittest.main()
