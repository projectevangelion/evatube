"""Network layer using Python standard library with retries and connection pooling."""

import http.cookiejar
import json
import ssl
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Dict, Iterator, Optional
from ..utils.errors import NetworkError


DEFAULT_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
)


class Response:
    """Wrapper around urllib response providing convenience helpers."""

    def __init__(self, raw_resp, url: str):
        self._raw = raw_resp
        self.url = url
        self.status = getattr(raw_resp, "status", 200)
        self.headers = {k.lower(): v for k, v in raw_resp.headers.items()} if hasattr(raw_resp, "headers") else {}
        self._content: Optional[bytes] = None

    @property
    def content(self) -> bytes:
        if self._content is None:
            self._content = self._raw.read()
        return self._content

    @property
    def text(self) -> str:
        content = self.content
        encoding = "utf-8"
        content_type = self.headers.get("content-type", "")
        if "charset=" in content_type:
            encoding = content_type.split("charset=")[-1].split(";")[0].strip()
        return content.decode(encoding, errors="replace")

    def json(self) -> Any:
        return json.loads(self.text)

    def iter_content(self, chunk_size: int = 1024 * 1024) -> Iterator[bytes]:
        """Stream response in chunks without loading entire payload into memory."""
        while True:
            chunk = self._raw.read(chunk_size)
            if not chunk:
                break
            yield chunk

    def close(self):
        if hasattr(self._raw, "close"):
            self._raw.close()


class NetworkClient:
    """HTTP Client providing connection pooling, cookies, and retry logic."""

    def __init__(self, user_agent: str = DEFAULT_USER_AGENT, timeout: int = 20, max_retries: int = 3):
        self.user_agent = user_agent
        self.timeout = timeout
        self.max_retries = max_retries
        self.cookie_jar = http.cookiejar.CookieJar()
        
        # Build urllib opener with cookie handling and unverified SSL fallback when necessary
        ssl_ctx = ssl.create_default_context()
        self.opener = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(self.cookie_jar),
            urllib.request.HTTPSHandler(context=ssl_ctx)
        )
        self.default_headers = {
            "User-Agent": self.user_agent,
            "Accept": "*/*",
            "Accept-Language": "en-US,en;q=0.9",
            "Sec-Fetch-Mode": "navigate",
        }

    def request(
        self,
        method: str,
        url: str,
        headers: Optional[Dict[str, str]] = None,
        data: Optional[bytes | str | Dict[str, Any]] = None,
        params: Optional[Dict[str, Any]] = None,
        stream: bool = False,
    ) -> Response:
        """Executes HTTP request with automatic retries on network failures."""
        if params:
            query = urllib.parse.urlencode(params)
            url = f"{url}?{query}" if "?" not in url else f"{url}&{query}"

        req_headers = dict(self.default_headers)
        if headers:
            req_headers.update(headers)

        payload = None
        if data is not None:
            if isinstance(data, dict):
                payload = urllib.parse.urlencode(data).encode("utf-8")
                req_headers.setdefault("Content-Type", "application/x-www-form-urlencoded")
            elif isinstance(data, str):
                payload = data.encode("utf-8")
            else:
                payload = data

        req = urllib.request.Request(url, data=payload, headers=req_headers, method=method.upper())

        last_error = None
        for attempt in range(1, self.max_retries + 1):
            try:
                raw_resp = self.opener.open(req, timeout=self.timeout)
                resp = Response(raw_resp, url)
                if not stream:
                    # Preload content so raw stream can be closed
                    _ = resp.content
                return resp
            except urllib.error.HTTPError as e:
                # 404, 403, 401 usually shouldn't be retried unless 429 (rate limit)
                if e.code in (429, 500, 502, 503, 504) and attempt < self.max_retries:
                    time.sleep(1.0 * attempt)
                    continue
                last_error = NetworkError(f"HTTP {e.code} Error for {url}: {e.reason}")
                break
            except (urllib.error.URLError, TimeoutError, ConnectionResetError) as e:
                last_error = NetworkError(f"Connection failed for {url}: {e}")
                if attempt < self.max_retries:
                    time.sleep(1.0 * attempt)
                    continue
                break

        raise last_error or NetworkError(f"Failed to fetch {url}")

    def get(self, url: str, headers: Optional[Dict[str, str]] = None, params: Optional[Dict[str, Any]] = None, stream: bool = False) -> Response:
        return self.request("GET", url, headers=headers, params=params, stream=stream)

    def post(self, url: str, headers: Optional[Dict[str, str]] = None, data: Optional[Any] = None) -> Response:
        return self.request("POST", url, headers=headers, data=data)

    def get_html(self, url: str, headers: Optional[Dict[str, str]] = None) -> str:
        return self.get(url, headers=headers).text

    def get_json(self, url: str, headers: Optional[Dict[str, str]] = None) -> Any:
        return self.get(url, headers=headers).json()
