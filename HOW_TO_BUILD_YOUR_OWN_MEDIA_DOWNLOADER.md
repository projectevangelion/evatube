# Building Your Own Video & Media Downloader (Architecture & Implementation Guide)

This document provides a comprehensive technical analysis of the **`evatube` / `yt-dlp`** codebase and a step-by-step engineering blueprint for building your own media extraction and downloading engine from scratch.

---

## 1. Deep Analysis of this Repository (`yt-dlp` / `evatube`)

The codebase in this directory is the source for **`yt-dlp`** (the modern, feature-rich fork of `youtube-dl`), one of the most sophisticated open-source media scraping and downloading engines in existence.

### 1.1 High-Level Architecture Overview

The system operates as a **pipeline-based extraction and media processing engine**:

```
+-------------------------------------------------------------------------+
|                              Input URL                                  |
+-------------------------------------------------------------------------+
                                    |
                                    v
+-------------------------------------------------------------------------+
|                  URL Dispatcher & Extractor Registry                    |
|       (Matches URL against 940+ site regex patterns in extractor/)      |
+-------------------------------------------------------------------------+
                                    |
                                    v
+-------------------------------------------------------------------------+
|                        InfoExtractor Instance                           |
|  - Network Layer (Session / Headers / Proxies / TLS Impersonation)      |
|  - HTML / JSON / Manifest Scraping                                      |
|  - JS AST Interpreter (YouTube cipher / n-token descrambling)           |
+-------------------------------------------------------------------------+
                                    |
                                    v
+-------------------------------------------------------------------------+
|                       Standardized InfoDict                             |
|  { id, title, duration, uploader, thumbnails, subtitles, formats: [...] }|
+-------------------------------------------------------------------------+
                                    |
                                    v
+-------------------------------------------------------------------------+
|                    Format Selector & Downloader                         |
|  - Direct HTTP (Range requests / resumable)                             |
|  - Native HLS (M3U8 master/media playlists, TS/fMP4 chunks, AES-128)    |
|  - DASH (MPD manifests, chunk initialization)                           |
|  - External engines (aria2c, ffmpeg, curl)                              |
+-------------------------------------------------------------------------+
                                    |
                                    v
+-------------------------------------------------------------------------+
|                       Post-Processing Pipeline                          |
|  - FFmpeg Audio/Video Muxing (lossless -c copy)                         |
|  - Metadata Tagging (ID3, MP4 atoms)                                    |
|  - Thumbnail Embedding & Subtitle Conversion                            |
+-------------------------------------------------------------------------+
                                    |
                                    v
+-------------------------------------------------------------------------+
|                           Final Media File                              |
+-------------------------------------------------------------------------+
```

### 1.2 Core Module Breakdown

| Directory / Module | Role & Responsibility | Key Classes / Files |
| :--- | :--- | :--- |
| **`yt_dlp/YoutubeDL.py`** | **Central Orchestrator**: Coordinates URL matching, downloads, format selection, retry logic, and post-processing hooks. | `class YoutubeDL` |
| **`yt_dlp/extractor/`** | **Site Extractors (940+ sites)**: Parses platform-specific web pages, APIs, and manifests into a unified data contract. | `InfoExtractor`, `youtube.py`, `vimeo.py`, `tiktok.py` |
| **`yt_dlp/downloader/`** | **Transport & Fragment Assembler**: Handles raw byte retrieval across protocols, segmented streams, AES decryption, and resumable downloads. | `FileDownloader`, `HttpFD`, `HlsFD`, `FragmentFD`, `DashFD` |
| **`yt_dlp/postprocessor/`** | **FFmpeg & Media Fixups**: Muxes separate audio/video tracks, tags ID3/MP4 metadata, embeds subtitles/thumbnails, and fixes stream timestamps. | `FFmpegPostProcessor`, `FFmpegMergerPP`, `EmbedThumbnailPP` |
| **`yt_dlp/networking/`** | **Pluggable Network Layer**: Manages sessions, proxy routing, HTTP/2, cookies, and TLS fingerprint impersonation (`curl_cffi`). | `RequestDirector`, `ImpersonateRequestHandler` |
| **`yt_dlp/jsinterp.py`** | **JavaScript AST Interpreter**: Mini JS execution sandbox used to solve dynamic challenges (e.g. YouTube's signature deobfuscation and `n`-token descrambling). | `JSInterpreter` |
| **`yt_dlp/options.py`** | **CLI & Config Parser**: Hundreds of flags managing format filters, network proxies, output templates, and auth. | `parseOpts` |

---

## 2. Core Concepts You Must Implement

If you build your own media downloader (whether in **Python, Go, Rust, or TypeScript**), you must design around these 5 fundamental building blocks:

### 1. The Unified Extraction Contract (`InfoDict`)
Every website structures video data differently (embedded HTML JSON, REST APIs, GraphQL, Player configs). Your extractors must normalize this data into a standardized dictionary:
```json
{
  "id": "dQw4w9WgXcQ",
  "title": "Never Gonna Give You Up",
  "uploader": "Rick Astley",
  "duration": 213,
  "thumbnail": "https://.../thumb.jpg",
  "formats": [
    {
      "format_id": "1080p",
      "url": "https://.../video_1080.mp4",
      "ext": "mp4",
      "width": 1920,
      "height": 1080,
      "vcodec": "avc1.640028",
      "acodec": "none",
      "tbr": 4500,
      "protocol": "https"
    },
    {
      "format_id": "audio_best",
      "url": "https://.../audio.m4a",
      "ext": "m4a",
      "acodec": "mp4a.40.2",
      "vcodec": "none",
      "abr": 160,
      "protocol": "https"
    }
  ]
}
```

### 2. Media Streaming Protocols (Why Simple Downloads Aren't Enough)
Most modern streaming platforms **do not provide a single static `.mp4` file URL**. Instead, they use adaptive bitrate streaming:
- **Direct HTTP Progressive**: Single file, easy download with byte-range resume (`Range: bytes=start-end`).
- **HLS (HTTP Live Streaming - `.m3u8`)**: A master playlist pointing to media playlists with hundreds of tiny `.ts` or `.m4s` chunks (often encrypted with AES-128).
- **DASH (Dynamic Adaptive Streaming over HTTP - `.mpd`)**: XML manifest with `Initialization` segments and chunk index ranges.
- **Adaptive Separation**: High resolutions (1080p, 4K, 8K) serve video and audio as separate tracks. Your tool must download both and merge them with FFmpeg.

---

## 3. Step-by-Step Guide: Building Your Own Media Downloader

Here is how to design and code your custom media downloader from scratch.

### Phase 1: Recommended Project Structure

```
my_downloader/
│
├── my_downloader/
│   ├── __init__.py           # Package root & public API
│   ├── core.py               # Main Orchestrator (like YoutubeDL.py)
│   │
│   ├── extractors/           # Scrapers & API parsers
│   │   ├── __init__.py       # Auto-loader and registry
│   │   ├── base.py           # BaseExtractor abstract class
│   │   ├── generic.py        # Generic OpenGraph / HTML5 video finder
│   │   ├── direct_link.py    # Raw .mp4 / .webm URLs
│   │   ├── soundcloud.py     # Example audio API extractor
│   │   └── youtube.py        # YouTube scraper / API handler
│   │
│   ├── downloaders/          # Byte fetching & stream assemblers
│   │   ├── __init__.py
│   │   ├── base.py           # BaseDownloader
│   │   ├── http.py           # Progressive HTTP chunk downloader
│   │   └── hls.py            # M3U8 parser & segment worker pool
│   │
│   ├── processors/           # FFmpeg integrations & tags
│   │   ├── __init__.py
│   │   ├── ffmpeg.py         # Muxer, transcoder, thumbnail embedder
│   │   └── metadata.py       # ID3 / MP4 tag editor
│   │
│   └── network/              # HTTP client & session management
│       ├── __init__.py
│       └── client.py         # Requests / httpx / curl_cffi wrapper
│
├── cli.py                    # Command-line entrypoint
├── pyproject.toml            # Dependencies and packaging
└── README.md
```

---

### Phase 2: Core Implementation Code (Ready-to-Use Foundation)

Below is a complete, working, modular architecture in Python that you can use as your foundation.

#### Step 1: Base Extractor Framework (`extractors/base.py`)
```python
import re
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional

class BaseExtractor(ABC):
    """Base class for all website extractors."""
    
    # Regex pattern to match supported URLs
    _VALID_URL: str = r""
    IE_NAME: str = "base"

    def __init__(self, network_client):
        self.client = network_client

    @classmethod
    def suitable(cls, url: str) -> bool:
        """Check if this extractor handles the given URL."""
        return re.match(cls._VALID_URL, url) is not None

    @abstractmethod
    def extract(self, url: str) -> Dict[str, Any]:
        """Extract metadata and format URLs. Must return standard InfoDict."""
        pass
```

#### Step 2: Generic HTML5 / OpenGraph Extractor (`extractors/generic.py`)
```python
import re
from .base import BaseExtractor
from urllib.parse import urljoin

class GenericExtractor(BaseExtractor):
    """Fallback extractor for any webpage containing standard HTML5 video or OpenGraph tags."""
    
    _VALID_URL = r"https?://.+"
    IE_NAME = "generic"

    def extract(self, url: str):
        response = self.client.get(url)
        html = response.text

        # 1. Extract title from OpenGraph or <title> tag
        title_match = re.search(r'<meta\s+property=["\']og:title["\']\s+content=["\'](.*?)["\']', html, re.I)
        if not title_match:
            title_match = re.search(r'<title>(.*?)</title>', html, re.I)
        title = title_match.group(1) if title_match else "Unknown Video"

        # 2. Look for <video src="..."> or <source src="...">
        video_match = re.search(r'<video[^>]+src=["\'](.*?)["\']', html, re.I)
        if not video_match:
            video_match = re.search(r'<source[^>]+src=["\'](.*?)["\']', html, re.I)

        formats = []
        if video_match:
            video_url = urljoin(url, video_match.group(1))
            ext = "mp4" if ".mp4" in video_url else "m3u8" if ".m3u8" in video_url else "webm"
            formats.append({
                "format_id": "http_default",
                "url": video_url,
                "ext": ext,
                "protocol": "m3u8" if ext == "m3u8" else "https"
            })

        return {
            "id": re.sub(r'\W+', '_', url)[-20:],
            "title": title.strip(),
            "webpage_url": url,
            "formats": formats
        }
```

#### Step 3: Native Multi-Threaded HLS Downloader (`downloaders/hls.py`)
```python
import os
import re
import urllib.parse
from concurrent.futures import ThreadPoolExecutor, as_completed

class HLSDownloader:
    """Parses M3U8 playlists and downloads TS segments concurrently."""
    
    def __init__(self, client, max_workers=6):
        self.client = client
        self.max_workers = max_workers

    def _parse_m3u8_segments(self, m3u8_url: str):
        res = self.client.get(m3u8_url)
        lines = res.text.strip().splitlines()
        segments = []
        
        # Check if master playlist
        if any(line.startswith("#EXT-X-STREAM-INF") for line in lines):
            for i, line in enumerate(lines):
                if line.startswith("#EXT-X-STREAM-INF") and i + 1 < len(lines):
                    sub_url = urllib.parse.urljoin(m3u8_url, lines[i+1])
                    return self._parse_m3u8_segments(sub_url)

        # Parse media playlist segments
        for line in lines:
            line = line.strip()
            if line and not line.startswith("#"):
                seg_url = urllib.parse.urljoin(m3u8_url, line)
                segments.append(seg_url)
                
        return segments

    def download(self, m3u8_url: str, output_path: str, progress_callback=None):
        segments = self._parse_m3u8_segments(m3u8_url)
        if not segments:
            raise ValueError("No video segments found in M3U8 playlist.")

        total = len(segments)
        downloaded_chunks = {}

        def fetch_chunk(index, url):
            res = self.client.get(url)
            return index, res.content

        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            futures = [executor.submit(fetch_chunk, idx, url) for idx, url in enumerate(segments)]
            completed = 0
            for future in as_completed(futures):
                idx, content = future.result()
                downloaded_chunks[idx] = content
                completed += 1
                if progress_callback:
                    progress_callback(completed, total)

        # Concat segments into single output file
        with open(output_path, "wb") as f_out:
            for idx in range(total):
                f_out.write(downloaded_chunks[idx])

        return output_path
```

#### Step 4: Progressive HTTP Downloader with Chunking (`downloaders/http.py`)
```python
import os

class HTTPDownloader:
    """Downloads single file streams with progress reporting."""
    
    def __init__(self, client):
        self.client = client

    def download(self, url: str, output_path: str, progress_callback=None):
        response = self.client.get(url, stream=True)
        total_size = int(response.headers.get('content-length', 0))
        downloaded = 0

        with open(output_path, 'wb') as f:
            for chunk in response.iter_content(chunk_size=1024 * 1024):  # 1MB chunks
                if chunk:
                    f.write(chunk)
                    downloaded += len(chunk)
                    if progress_callback and total_size:
                        progress_callback(downloaded, total_size)
                        
        return output_path
```

#### Step 5: FFmpeg Post-Processor & Merger (`processors/ffmpeg.py`)
```python
import os
import subprocess
import shutil

class FFmpegProcessor:
    """Handles audio/video stream muxing and format conversion."""
    
    def __init__(self):
        if not shutil.which("ffmpeg"):
            raise RuntimeError("FFmpeg is required on system PATH to mux media streams.")

    def merge_audio_video(self, video_path: str, audio_path: str, output_path: str):
        """Mux separated video and audio streams losslessly without re-encoding."""
        cmd = [
            "ffmpeg", "-y",
            "-i", video_path,
            "-i", audio_path,
            "-c:v", "copy",
            "-c:a", "copy",
            output_path
        ]
        subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)
        # Cleanup temporary files
        if os.path.exists(video_path): os.remove(video_path)
        if os.path.exists(audio_path): os.remove(audio_path)
        return output_path

    def extract_audio(self, video_path: str, output_path: str, format="mp3"):
        """Extract and transcode audio to mp3/m4a/flac."""
        cmd = [
            "ffmpeg", "-y",
            "-i", video_path,
            "-vn",
            "-c:a", "libmp3lame" if format == "mp3" else "aac",
            "-b:a", "192k",
            output_path
        ]
        subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)
        return output_path
```

#### Step 6: The Main Orchestrator Engine (`core.py`)
```python
import requests
import re
import os
from .extractors.generic import GenericExtractor
from .downloaders.http import HTTPDownloader
from .downloaders.hls import HLSDownloader
from .processors.ffmpeg import FFmpegProcessor

class MyDownloader:
    """Core entrypoint coordinating extractors, downloaders, and post-processors."""
    
    def __init__(self, output_dir="."):
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        })
        self.extractors = [
            GenericExtractor(self.session)
            # Add custom extractors here (YouTubeExtractor, TikTokExtractor, etc.)
        ]
        self.http_downloader = HTTPDownloader(self.session)
        self.hls_downloader = HLSDownloader(self.session)
        self.ffmpeg = FFmpegProcessor()
        self.output_dir = output_dir

    def get_extractor(self, url: str):
        for ie in self.extractors:
            if ie.suitable(url):
                return ie
        raise ValueError(f"No extractor found for URL: {url}")

    def download(self, url: str):
        print(f"[*] Extracting metadata for: {url}")
        ie = self.get_extractor(url)
        info = ie.extract(url)
        
        title = info.get("title", "download")
        safe_title = re.sub(r'[\/*?:"<>|]', "", title)
        formats = info.get("formats", [])
        
        if not formats:
            raise RuntimeError("No downloadable formats found.")

        # Pick best format (or first available)
        selected_format = formats[0]
        ext = selected_format.get("ext", "mp4")
        target_file = os.path.join(self.output_dir, f"{safe_title}.{ext}")

        print(f"[*] Downloading '{title}' as .{ext}...")
        
        if selected_format.get("protocol") == "m3u8":
            self.hls_downloader.download(selected_format["url"], target_file, 
                progress_callback=lambda c, t: print(f"\rProgress: {c}/{t} chunks ({(c/t)*100:.1f}%)", end=""))
        else:
            self.http_downloader.download(selected_format["url"], target_file,
                progress_callback=lambda d, t: print(f"\rProgress: {d/(1024*1024):.2f}MB / {t/(1024*1024):.2f}MB", end=""))

        print(f"\n[+] Download completed successfully: {target_file}")
        return target_file
```

---

## 4. Advanced Engineering Challenges & How yt-dlp Solves Them

When you expand your custom downloader beyond simple sites, you will encounter the following real-world engineering challenges:

### 1. YouTube's Signature Cipher & `n`-Parameter
- **The Problem**: YouTube obfuscates the audio/video stream URLs using JavaScript functions that shuffle characters in the signature parameter (`s`) and dynamically calculate an `n` rate-limiting token.
- **The Solution**: 
  - Look at `yt_dlp/jsinterp.py`. It implements a pure Python mini-AST interpreter that parses JavaScript functions from `base.js` without requiring full Node.js or browser overhead.
  - In your custom downloader, you can either:
    1. Parse the AST using `esprima-python` / `slimit` or `yt-dlp`'s interpreter.
    2. Delegate execution to an embedded JavaScript runtime like `quickjs` (`quickjs-py`) or `deno` / `node`.

### 2. Browser TLS Fingerprinting & Bot Protection (Cloudflare / Akamai)
- **The Problem**: Modern sites block standard HTTP libraries (like basic `requests` or `urllib`) because their TLS Client Hello fingerprint (JA3/JA4) differs from genuine Chrome/Firefox browsers.
- **The Solution**:
  - Look at `yt_dlp/networking/_curlcffi.py` and `impersonate.py`.
  - Use `curl_cffi` (Python) or `tls-client` (Go/Rust), which forge genuine Chrome/Safari TLS fingerprints and HTTP/2 settings.

### 3. Audio/Video Separation (DASH / Adaptive Streaming)
- **The Problem**: 1080p, 4K, and 60fps streams on YouTube, Vimeo, and Reddit serve video without audio.
- **The Solution**:
  - Download `video_stream.mp4` and `audio_stream.m4a` into temporary scratch files simultaneously.
  - Run `ffmpeg -i video.mp4 -i audio.m4a -c copy output.mp4` to merge them losslessly in milliseconds.

### 4. DRM (Digital Rights Management)
- **Important Note**: Platforms like Netflix, Spotify, or protected DRM streams use Widevine/FairPlay encryption. General media downloaders (including yt-dlp) intentionally **do not decrypt DRM-protected content**. Never attempt to bypass DRM in a public tool.

---

## 5. Technology Stack Comparison for Your Custom Tool

| Language | Pros | Cons | Best Suited For |
| :--- | :--- | :--- | :--- |
| **Python** *(yt-dlp stack)* | Vast ecosystem, rapid scraper development, rich regex, easy FFmpeg wrappers. | Higher memory per concurrent thread, slower raw byte crunching. | **Best all-round choice for rapid site support and scrapers.** |
| **Go (Golang)** | Single static binary, ultra-fast concurrency with goroutines, lightweight memory footprint. | Scraper code is more verbose, no built-in dynamic JS evaluation. | **High-throughput microservices / backend download workers.** |
| **Rust** | Zero-cost abstractions, maximum safety and performance, native async (`tokio`). | Slower development time for writing hundreds of scraper rules. | **Ultra-high-performance native desktop engines or CLI core.** |
| **Node.js / TypeScript** | Native JS execution (runs site scripts natively without emulation), great async I/O. | Distribution requires Node runtime or heavy pkg bundling. | **Full-stack web downloader apps with Electron or Next.js.** |

---

## 6. Implementation Roadmap to Build Your Own

1. **Milestone 1: Proof of Concept (1-2 Days)**
   - Implement `core.py`, `BaseExtractor`, and `HTTPDownloader`.
   - Support direct MP4 links and one simple media API (e.g. SoundCloud or a basic video site).
2. **Milestone 2: HLS Stream Support (3-5 Days)**
   - Implement `HLSDownloader` to parse `.m3u8` playlists and download segments concurrently.
3. **Milestone 3: FFmpeg Muxer & Audio Extractor (1 Week)**
   - Integrate FFmpeg subprocess execution for video+audio merging and format conversion.
4. **Milestone 4: Reverse-Engineering Extractors (Ongoing)**
   - Inspect network tabs in DevTools (F12) for sites you want to support.
   - Look for internal API requests (`/api/v1/player`, `/graphql`, `.m3u8` manifests) rather than parsing raw DOM elements.
5. **Milestone 5: Advanced Features & Packaging**
   - Add a CLI interface with `click` or `rich` for animated download bars.
   - Package as a pip package or standalone binary (`pyinstaller` / `nuitka`).
