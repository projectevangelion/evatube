"""Exceptions for EvaTube."""

class EvaTubeError(Exception):
    """Base exception for all EvaTube errors."""
    pass


class ExtractorError(EvaTubeError):
    """Raised when metadata extraction fails."""
    pass


class UnsupportedURLError(ExtractorError):
    """Raised when no suitable extractor is found for a given URL."""
    pass


class DownloadError(EvaTubeError):
    """Raised when a media download fails."""
    pass


class PostProcessorError(EvaTubeError):
    """Raised when FFmpeg or post-processing fails."""
    pass


class NetworkError(EvaTubeError):
    """Raised when an HTTP or connection error occurs."""
    pass
