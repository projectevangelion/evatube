"""Sanitization and formatting utilities."""

import os
import re
import unicodedata

# Reserved filenames on Windows
_WINDOWS_RESERVED = {
    'CON', 'PRN', 'AUX', 'NUL', 'COM1', 'COM2', 'COM3', 'COM4', 'COM5',
    'COM6', 'COM7', 'COM8', 'COM9', 'LPT1', 'LPT2', 'LPT3', 'LPT4',
    'LPT5', 'LPT6', 'LPT7', 'LPT8', 'LPT9'
}


def sanitize_filename(filename: str, max_length: int = 200) -> str:
    """
    Sanitizes a string to be a safe filesystem filename across Linux, macOS, and Windows.
    """
    if not filename:
        return "download"

    # Normalize unicode
    filename = unicodedata.normalize('NFKC', filename)

    # Strip dangerous characters: /\?%*:|"<>
    sanitized = re.sub(r'[\/\\?%*:|"<>]+', '_', filename)

    # Remove non-printable / control characters
    sanitized = re.sub(r'[\x00-\x1f\x7f]', '', sanitized)

    # Strip leading and trailing whitespace and periods
    sanitized = sanitized.strip('. ')

    # Avoid Windows reserved names
    root, ext = os.path.splitext(sanitized)
    if root.upper() in _WINDOWS_RESERVED:
        sanitized = f"_{sanitized}"

    # Enforce maximum filename length
    if len(sanitized) > max_length:
        root, ext = os.path.splitext(sanitized)
        sanitized = root[:max_length - len(ext)] + ext

    return sanitized or "download"


def format_bytes(size: int | float | None) -> str:
    """Format bytes into human-readable string (e.g. 14.50 MiB)."""
    if size is None or size < 0:
        return "N/A"
    
    units = ['B', 'KiB', 'MiB', 'GiB', 'TiB']
    s = float(size)
    for unit in units:
        if s < 1024.0 or unit == units[-1]:
            return f"{s:.2f} {unit}"
        s /= 1024.0
    return f"{s:.2f} B"


def format_duration(seconds: int | float | None) -> str:
    """Format seconds into HH:MM:SS or MM:SS."""
    if seconds is None or seconds < 0:
        return "N/A"
    
    total_seconds = int(seconds)
    hours = total_seconds // 3600
    minutes = (total_seconds % 3600) // 60
    secs = total_seconds % 60

    if hours > 0:
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"
    return f"{minutes:02d}:{secs:02d}"


def format_speed(bytes_per_sec: float | None) -> str:
    """Format speed in bytes/sec into human-readable rate."""
    if bytes_per_sec is None or bytes_per_sec <= 0:
        return "-- B/s"
    return f"{format_bytes(bytes_per_sec)}/s"
