"""CLI entrypoint for EvaTube with dedicated subcommands."""

import argparse
import os
import sys
from .core import EvaTube
from .utils.errors import EvaTubeError


def main():
    parser = argparse.ArgumentParser(
        prog="evatube",
        description="EvaTube: High-performance, modular media extractor and downloader.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""Commands:
  evatube format <url>     Inspect video metadata and list all available streaming formats
  evatube mp3 <url>        Download track and convert directly to MP3 audio
  evatube mp4 <url>        Download video in best quality and mux into MP4
  evatube download <url>   Download with custom format filters

Examples:
  evatube format "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
  evatube mp3 "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
  evatube mp4 "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
  evatube mp4 -q 1080p "https://www.youtube.com/watch?v=dQw4w9WgXcQ"
  evatube mp3 --embed-thumbnail "https://soundcloud.com/artist/track"
        """
    )

    parser.add_argument("-v", "--version", action="version", version="EvaTube 1.0.0")

    subparsers = parser.add_subparsers(dest="subcommand", help="Command to execute")

    # --- 1. format / info subcommand ---
    p_format = subparsers.add_parser("format", aliases=["formats", "info"], help="List all available streaming formats and video metadata")
    p_format.add_argument("url", help="URL of the video or audio track")

    # --- 2. mp3 subcommand ---
    p_mp3 = subparsers.add_parser("mp3", aliases=["audio"], help="Download audio track and convert directly to MP3")
    p_mp3.add_argument("url", help="URL of the media track to download as MP3")
    p_mp3.add_argument("-o", "--output-dir", default="./downloads", help="Output directory (default: ./downloads)")
    p_mp3.add_argument("--embed-thumbnail", action="store_true", help="Embed thumbnail cover art into MP3 file")
    p_mp3.add_argument("--no-progress", action="store_true", help="Disable dynamic progress bar")

    # --- 3. mp4 subcommand ---
    p_mp4 = subparsers.add_parser("mp4", aliases=["video"], help="Download best video stream with audio muxed as MP4")
    p_mp4.add_argument("url", help="URL of the video to download as MP4")
    p_mp4.add_argument("-q", "--quality", default="best", help="Quality preference (e.g. best, 2160p, 1440p, 1080p, 720p, 480p, 360p, or itag). Default: best")
    p_mp4.add_argument("-o", "--output-dir", default="./downloads", help="Output directory (default: ./downloads)")
    p_mp4.add_argument("--embed-thumbnail", action="store_true", help="Embed thumbnail cover into MP4 file")
    p_mp4.add_argument("-t", "--threads", type=int, default=8, help="Concurrent worker threads for HLS streams (default: 8)")
    p_mp4.add_argument("--no-progress", action="store_true", help="Disable dynamic progress bar")

    # --- 4. download subcommand ---
    p_dl = subparsers.add_parser("download", help="Download with custom format specification")
    p_dl.add_argument("url", help="URL of the media to download")
    p_dl.add_argument("-f", "--format", default="best", help="Format code or filter (e.g. best, bestaudio, worst, or format ID)")
    p_dl.add_argument("-x", "--extract-audio", action="store_true", help="Extract audio track")
    p_dl.add_argument("--audio-format", default="mp3", choices=["mp3", "m4a", "aac", "flac", "wav", "opus"], help="Target audio format")
    p_dl.add_argument("-o", "--output-dir", default="./downloads", help="Output directory (default: ./downloads)")
    p_dl.add_argument("--embed-thumbnail", action="store_true", help="Embed thumbnail")
    p_dl.add_argument("-t", "--threads", type=int, default=8, help="Concurrent worker threads for HLS (default: 8)")
    p_dl.add_argument("--no-progress", action="store_true", help="Disable progress bar")

    # Allow direct URL shortcut if first argument looks like a URL or option
    if len(sys.argv) > 1 and sys.argv[1] not in ("format", "formats", "info", "mp3", "audio", "mp4", "video", "download", "-h", "--help", "-v", "--version"):
        # Default to 'mp4' if first argument is a URL
        if sys.argv[1].startswith("http://") or sys.argv[1].startswith("https://") or "youtu" in sys.argv[1]:
            sys.argv.insert(1, "mp4")

    args = parser.parse_args()

    if not args.subcommand:
        parser.print_help()
        sys.exit(1)

    app = EvaTube(
        output_dir=getattr(args, "output_dir", "./downloads"),
        show_progress=not getattr(args, "no_progress", False),
        max_workers=getattr(args, "threads", 8)
    )

    try:
        # Command: format / info
        if args.subcommand in ("format", "formats", "info"):
            print(f"[*] Extracting available formats for: {args.url}")
            info = app.extract_info(args.url)
            app.print_info(info)

        # Command: mp3 / audio
        elif args.subcommand in ("mp3", "audio"):
            app.download(
                url=args.url,
                format_spec="bestaudio",
                extract_audio=True,
                audio_format="mp3",
                embed_thumbnail=args.embed_thumbnail
            )

        # Command: mp4 / video
        elif args.subcommand in ("mp4", "video"):
            # Resolve quality shortcut if specified (e.g. '1080p', '720p', '4k')
            quality_spec = args.quality
            if quality_spec in ("4k", "2160", "2160p"):
                quality_spec = "313"  # or resolution match
            elif quality_spec in ("2k", "1440", "1440p"):
                quality_spec = "271"
            elif quality_spec in ("1080", "1080p"):
                quality_spec = "137"
            elif quality_spec in ("720", "720p"):
                quality_spec = "136"
            elif quality_spec in ("480", "480p"):
                quality_spec = "135"
            elif quality_spec in ("360", "360p"):
                quality_spec = "134"

            app.download(
                url=args.url,
                format_spec=quality_spec,
                extract_audio=False,
                embed_thumbnail=args.embed_thumbnail
            )

        # Command: download
        elif args.subcommand == "download":
            app.download(
                url=args.url,
                format_spec=args.format,
                extract_audio=args.extract_audio,
                audio_format=args.audio_format,
                embed_thumbnail=args.embed_thumbnail
            )

    except EvaTubeError as e:
        sys.stderr.write(f"\n[!] Error: {e}\n")
        sys.exit(1)
    except KeyboardInterrupt:
        sys.stderr.write("\n[!] Operation canceled by user.\n")
        sys.exit(130)


if __name__ == "__main__":
    main()
