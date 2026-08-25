import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
"""Unit tests for CLI argument routing."""

import unittest
from unittest.mock import patch, MagicMock
from evatube.__main__ import main


class TestCLI(unittest.TestCase):

    @patch("evatube.__main__.EvaTube")
    def test_cli_format_subcommand(self, mock_evatube_cls):
        mock_app = MagicMock()
        mock_evatube_cls.return_value = mock_app
        with patch.object(sys, "argv", ["evatube", "format", "https://www.youtube.com/watch?v=dQw4w9WgXcQ"]):
            main()
            mock_app.extract_info.assert_called_once_with("https://www.youtube.com/watch?v=dQw4w9WgXcQ")
            mock_app.print_info.assert_called_once()

    @patch("evatube.__main__.EvaTube")
    def test_cli_mp3_subcommand(self, mock_evatube_cls):
        mock_app = MagicMock()
        mock_evatube_cls.return_value = mock_app
        with patch.object(sys, "argv", ["evatube", "mp3", "https://soundcloud.com/test/track"]):
            main()
            mock_app.download.assert_called_once_with(
                url="https://soundcloud.com/test/track",
                format_spec="bestaudio",
                extract_audio=True,
                audio_format="mp3",
                embed_thumbnail=False
            )

    @patch("evatube.__main__.EvaTube")
    def test_cli_mp4_subcommand(self, mock_evatube_cls):
        mock_app = MagicMock()
        mock_evatube_cls.return_value = mock_app
        with patch.object(sys, "argv", ["evatube", "mp4", "-q", "1080p", "https://www.youtube.com/watch?v=dQw4w9WgXcQ"]):
            main()
            mock_app.download.assert_called_once_with(
                url="https://www.youtube.com/watch?v=dQw4w9WgXcQ",
                format_spec="137",
                extract_audio=False,
                embed_thumbnail=False
            )


if __name__ == "__main__":
    unittest.main()
