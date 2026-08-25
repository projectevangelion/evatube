# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

---

## [1.0.0] - 2026-08-25

### Added

- **Core Architecture**:
  - Central orchestrator engine (`EvaTube` class) managing extraction, format selection, downloading, and post-processing.
  - Zero third-party Python runtime dependencies using standard library modules (`urllib`, `ssl`, `json`, `concurrent.futures`, `re`, `argparse`).
  - Extractor registry pattern for modular platform scrapers.
- **Extractors**:
  - Universal YouTube extractor supporting videos, shorts, music, and embeds with multi-client Innertube fallback (VisionOS, iOS, Web Embedded, Android).
  - SoundCloud extractor supporting hydration metadata, transcodings resolution, and artwork extraction.
  - Direct link extractor handling direct URLs for `.mp4`, `.webm`, `.mkv`, `.m3u8`, `.mp3`, `.m4a`, `.flac`, `.wav`.
  - Generic extractor scraping HTML5 video tags, OpenGraph video metadata, and JSON-LD schema embeds.
- **Downloaders**:
  - High-performance progressive HTTP chunked range downloader with connection pooling, retries, and resume capability.
  - Native multi-threaded HLS downloader parsing M3U8 master/media playlists and fetching TS/fMP4 chunks concurrently.
- **Post-Processing with FFmpeg**:
  - Lossless stream muxing (`-c copy`) for separate adaptive video and audio tracks.
  - Audio extraction and transcoding to MP3, M4A, AAC, FLAC, WAV, Opus.
  - Thumbnail cover art embedding into MP3 and MP4 media files.
- **CLI Subcommands**:
  - `evatube format <url>`: Inspect available formats, bitrates, resolutions, codecs, and container types.
  - `evatube mp3 <url>`: Download track and transcode to MP3 with optional thumbnail embedding.
  - `evatube mp4 <url>`: Download best video stream and mux audio into MP4 with quality selectors.
  - `evatube download <url>`: Custom format filtering, thread configuration, and output path controls.
- **Cross-Platform Utilities**:
  - Filesystem-safe filename sanitization for Linux, macOS, and Windows (including reserved name protection).
  - Dynamic single-line terminal progress bars with download rate, ETA calculation, and byte formatting.
- **Test Suite**:
  - Unit tests covering extractors, models, sanitization, HLS parsing, network client, FFmpeg muxing, and CLI entry points.
