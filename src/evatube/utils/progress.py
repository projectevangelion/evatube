"""Terminal progress reporting for downloads."""

import sys
import time
from .sanitize import format_bytes, format_duration, format_speed


class ProgressBar:
    """Renders a dynamic single-line terminal progress bar."""

    def __init__(self, description: str = "Downloading", width: int = 30):
        self.description = description
        self.width = width
        self.start_time = time.time()
        self.last_update_time = self.start_time
        self.last_downloaded = 0
        self.current_speed = 0.0

    def update(self, downloaded: int, total: int | None):
        """Update progress bar with current downloaded bytes and total bytes."""
        now = time.time()
        dt = now - self.last_update_time

        # Calculate smoothed speed every 0.3s
        if dt >= 0.3:
            db = downloaded - self.last_downloaded
            self.current_speed = (db / dt) if dt > 0 else 0.0
            self.last_update_time = now
            self.last_downloaded = downloaded

        elapsed = now - self.start_time

        if total and total > 0:
            percent = min(100.0, (downloaded / total) * 100.0)
            filled = int(self.width * (downloaded / total))
            bar = "=" * filled + (">" if filled < self.width else "")
            bar = bar.ljust(self.width, " ")

            remaining_bytes = max(0, total - downloaded)
            eta = (remaining_bytes / self.current_speed) if self.current_speed > 0 else None
            eta_str = format_duration(eta) if eta is not None else "--:--"

            line = (
                f"\r{self.description}: [{bar}] {percent:5.1f}% "
                f"({format_bytes(downloaded)} / {format_bytes(total)}) "
                f"at {format_speed(self.current_speed)} ETA {eta_str}"
            )
        else:
            # Unknown total size (e.g. live stream or unmeasured chunk stream)
            line = (
                f"\r{self.description}: {format_bytes(downloaded)} "
                f"at {format_speed(self.current_speed)} (elapsed {format_duration(elapsed)})"
            )

        sys.stdout.write(line)
        sys.stdout.flush()

    def finish(self, message: str = "Complete!"):
        """Clear progress line and print completion."""
        sys.stdout.write(f"\r{' ' * 90}\r")
        sys.stdout.write(f"{self.description}: {message}\n")
        sys.stdout.flush()
