class CompressorError(Exception):
    """Base exception for expected compressor failures."""


class InputFileError(CompressorError):
    """Raised when an input cannot be read or decoded."""


class UnsupportedOutputFormatError(CompressorError):
    """Raised when the requested output format is unavailable or invalid."""


class CompressionError(CompressorError):
    """Raised when encoding or writing an output file fails."""
