import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
"""Unit tests for NetworkClient and Response models."""

import unittest
from unittest.mock import MagicMock, patch
import urllib.error
from evatube.network.client import NetworkClient, Response
from evatube.utils.errors import NetworkError


class TestNetworkClient(unittest.TestCase):

    def setUp(self):
        self.client = NetworkClient(timeout=5, max_retries=2)

    def test_response_text_and_json(self):
        mock_raw = MagicMock()
        mock_raw.status = 200
        mock_raw.headers = {"Content-Type": "application/json; charset=utf-8"}
        mock_raw.read.return_value = b"{\"status\": \"ok\", \"count\": 42}"

        resp = Response(mock_raw, "https://example.com/api")
        self.assertEqual(resp.status, 200)
        self.assertEqual(resp.content, b"{\"status\": \"ok\", \"count\": 42}")
        self.assertEqual(resp.text, "{\"status\": \"ok\", \"count\": 42}")
        self.assertEqual(resp.json(), {"status": "ok", "count": 42})

    def test_response_streaming_chunks(self):
        mock_raw = MagicMock()
        mock_raw.read.side_effect = [b"chunk1", b"chunk2", b""]
        resp = Response(mock_raw, "https://example.com/stream")
        chunks = list(resp.iter_content(chunk_size=6))
        self.assertEqual(chunks, [b"chunk1", b"chunk2"])

    @patch("urllib.request.OpenerDirector.open")
    def test_request_retry_on_server_error(self, mock_open):
        mock_error = urllib.error.HTTPError(
            url="https://example.com", code=500, msg="Server Error", hdrs={}, fp=None
        )
        mock_open.side_effect = [mock_error, mock_error]

        with self.assertRaises(NetworkError):
            self.client.get("https://example.com/fail")
        self.assertEqual(mock_open.call_count, 2)


if __name__ == "__main__":
    unittest.main()
