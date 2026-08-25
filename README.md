# EvaTube

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](https://opensource.org/licenses/MIT)
[![Python Version](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/downloads/)
[![CI Status](https://img.shields.io/badge/build-passing-brightgreen.svg)](https://github.com/projectevangelion/evatube/actions)
[![Code Style: Ruff](https://img.shields.io/badge/code%20style-ruff-000000.svg)](https://github.com/astral-sh/ruff)
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)](https://github.com/projectevangelion/evatube/blob/main/CONTRIBUTING.md)

**EvaTube** is a high-performance, modular media extraction and downloading engine written in Python with zero third-party runtime dependencies. It provides a robust command-line interface and Python API for downloading video and audio streams, extracting formats, and muxing adaptive tracks with FFmpeg.

---

## Features

- **Zero External Python Dependencies**: Built entirely using Python standard library primitives for network requests, connection pooling, and multi-threading.
- **Adaptive Stream Muxing**: Automatically pairs highest-resolution video-only streams with best-quality audio streams and merges them losslessly via FFmpeg.
- **Multi-threaded HLS Downloader**: Concurrently downloads segmented TS/fMP4 chunks from M3U8 master and media playlists.
- **High-Throughput Chunked Range HTTP**: Bypasses bandwidth throttling with byte-range chunked downloads and resume capabilities.
- **Multi-Platform Support**: Extractors for YouTube (Videos, Shorts, Music), SoundCloud, Direct URL streams (.mp4, .m3u8, .mp3, etc.), and generic HTML5/OpenGraph video embeds.
- **Audio Extraction & Tagging**: Direct conversion to MP3, AAC, FLAC, WAV, Opus, with thumbnail cover art embedding.
- **Cross-Platform Filename Sanitization**: Ensures safe filenames across Linux, macOS, and Windows filesystems.

---

## System Requirements

- **Python**: 3.10 or higher
- **FFmpeg**: Required for audio/video stream muxing, format conversion, and thumbnail embedding.
  - **Linux (Ubuntu/Debian)**: `sudo apt update && sudo apt install ffmpeg`
  - **macOS (Homebrew)**: `brew install ffmpeg`
  - **Windows (Chocolatey / Scoop)**: `choco install ffmpeg` or `scoop install ffmpeg`

---

## Installation

### Option 1: Install from Source (Recommended for Development)

```bash
git clone https://github.com/projectevangelion/evatube.git
cd evatube
pip install -e .
```

### Option 2: Build Wheel

```bash
python3 -m pip install --upgrade build
python3 -m build
pip install dist/*.whl
```

---

## Command-Line Usage

EvaTube provides intuitive subcommands for common operations:

### 1. View Formats and Metadata

Inspect available streaming qualities, codecs, container formats, and file sizes:

```bash
evatube format "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
```

### 2. Download as MP3 (Audio Extraction)

Extract and convert the best available audio stream directly to MP3:

```bash
# Basic audio download
evatube mp3 "https://www.youtube.com/watch?v=dQw4w9WgXcQ"

# Download with cover art embedding to a custom directory
evatube mp3 -o ~/Music --embed-thumbnail "https://soundcloud.com/artist/track"
```

### 3. Download as MP4 (Lossless Video + Audio Muxing)

Download video and audio streams, muxing them losslessly into an MP4 container:

```bash
# Best available quality
evatube mp4 "https://www.youtube.com/watch?v=dQw4w9WgXcQ"

# Target specific resolution
evatube mp4 -q 1080p "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
evatube mp4 -q 720p "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
evatube mp4 -q 4k -o ./downloads "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
```

### 4. Advanced Download with Custom Filters

Specify custom formats, audio codecs, and concurrent download workers:

```bash
# Download specific format code
evatube download -f 137 "https://www.youtube.com/watch?v=dQw4w9WgXcQ"

# Extract audio to FLAC with 16 parallel threads for HLS
evatube download -x --audio-format flac -t 16 "https://example.com/stream.m3u8"
```

---

## Python API Usage

EvaTube can be embedded directly into Python applications:

```python
from evatube import EvaTube

# Initialize the engine
app = EvaTube(output_dir="./downloads", show_progress=True)

# 1. Inspect metadata without downloading
info = app.extract_info("https://www.youtube.com/watch?v=dQw4w9WgXcQ")
print(f"Title: {info.title}")
print(f"Duration: {info.duration}s")
for fmt in info.formats:
    print(f"Format ID: {fmt.format_id} | Resolution: {fmt.resolution_str} | Codec: {fmt.vcodec}")

# 2. Download best MP4 video with audio muxing
video_path = app.download(
    url="https://www.youtube.com/watch?v=dQw4w9WgXcQ",
    format_spec="best",
    extract_audio=False
)
print(f"Downloaded video to: {video_path}")

# 3. Download and extract audio to MP3 with thumbnail
audio_path = app.download(
    url="https://soundcloud.com/artist-name/track-name",
    extract_audio=True,
    audio_format="mp3",
    embed_thumbnail=True
)
print(f"Downloaded audio to: {audio_path}")
```

---

## Supported Extractors

| Extractor | Platforms / Formats | Key Capabilities |
| :--- | :--- | :--- |
| **YouTube** | Standard videos, Shorts, Music | Multi-tier Innertube client fallback (VisionOS, iOS, Web, Android), adaptive format pairing |
| **SoundCloud** | Tracks, streams | Hydration metadata parsing, transcoding stream resolution, artwork tagging |
| **Direct** | `.mp4`, `.webm`, `.mkv`, `.m3u8`, `.mp3`, `.m4a`, etc. | Direct byte-range downloads and native HLS stream assembly |
| **Generic** | HTML5 video, OpenGraph, JSON-LD embeds | Fallback scraper for web pages with embedded media |

---

## Repository Structure

```
.
|-- .github/
|   |-- workflows/
|   |   |-- ci.yml              # Multi-OS, multi-Python CI pipeline
|   |   `-- release.yml         # Automated release & PyPI publishing
|   `-- ISSUE_TEMPLATE/         # GitHub issue forms and PR templates
|-- src/
|   `-- evatube/                # Core package
|       |-- core.py             # Orchestrator engine (EvaTube class)
|       |-- models.py           # Standardized MediaInfo & MediaFormat models
|       |-- network/            # HTTP client with retry and connection pooling
|       |-- extractors/         # Platform scrapers (YouTube, SoundCloud, Direct, Generic)
|       |-- downloaders/        # Progressive chunked HTTP & multi-threaded HLS downloaders
|       |-- processors/         # FFmpeg stream merger, audio transcoder, thumbnailer
|       `-- utils/              # Sanitizer, terminal progress bars, error types
|-- tests/                      # Unit and integration test suite
|-- cli.py                      # Root convenience launcher
|-- pyproject.toml              # Modern Python packaging configuration (PEP 517/621)
|-- MANIFEST.in                 # Source distribution manifest
|-- LICENSE                     # MIT License
|-- CONTRIBUTING.md             # Contribution guidelines
|-- CODE_OF_CONDUCT.md          # Contributor code of conduct
|-- SECURITY.md                 # Security policy and vulnerability reporting
|-- CHANGELOG.md                # Release history and changelog
`-- README.md                   # Main documentation
```

---

## Running Tests

Execute the test suite using Python standard `unittest` or `pytest`:

```bash
# Using Python unittest
python3 -m unittest discover -s tests -v

# Using pytest (if installed)
pytest
```

---

## Contributing

Contributions are welcome! Please read [CONTRIBUTING.md](CONTRIBUTING.md) and our [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) before submitting pull requests.

---

## License

This project is licensed under the MIT License. See the [LICENSE](LICENSE) file for details.
