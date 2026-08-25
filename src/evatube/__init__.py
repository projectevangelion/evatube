"""EvaTube - Lightweight, modular media downloader engine."""

from .core import EvaTube
from .models import MediaInfo, MediaFormat
from .extractors.registry import ExtractorRegistry
from .utils.errors import EvaTubeError, ExtractorError, DownloadError, PostProcessorError

__version__ = "1.0.0"
__all__ = [
    "EvaTube",
    "MediaInfo",
    "MediaFormat",
    "ExtractorRegistry",
    "EvaTubeError",
    "ExtractorError",
    "DownloadError",
    "PostProcessorError",
]
