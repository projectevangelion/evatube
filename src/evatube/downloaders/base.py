"""Base class for all downloaders."""

import os
from abc import ABC, abstractmethod
from typing import Callable, Optional
from ..models import MediaFormat
from ..network.client import NetworkClient
from ..utils.errors import DownloadError
from ..utils.progress import ProgressBar


# Progress callback signature: func(downloaded_bytes: int, total_bytes: Optional[int])
ProgressCallback = Callable[[int, Optional[int]], None]


class BaseDownloader(ABC):
    """Abstract base for streaming and progressive file downloaders."""

    def __init__(self, client: Optional[NetworkClient] = None, show_progress: bool = True):
        self.client = client or NetworkClient()
        self.show_progress = show_progress

    @abstractmethod
    def download(
        self,
        format_info: MediaFormat,
        output_filepath: str,
        progress_callback: Optional[ProgressCallback] = None,
    ) -> str:
        """Download media stream to output_filepath. Returns final downloaded path."""
        pass

    def _get_temp_filename(self, target_filepath: str) -> str:
        """Returns filepath with .part extension."""
        return f"{target_filepath}.part"
