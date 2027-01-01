from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path


class OutputFormat(StrEnum):
    AUTO = "auto"
    AVIF = "avif"
    WEBP = "webp"
    JPEG = "jpeg"
    PNG = "png"


@dataclass(frozen=True)
class CompressionOptions:
    output_format: OutputFormat
    quality: int = 80
    lossless: bool = False
    keep_metadata: bool = False
    overwrite: bool = False

    def __post_init__(self) -> None:
        if not 1 <= self.quality <= 100:
            raise ValueError("quality must be between 1 and 100")


@dataclass(frozen=True)
class CompressionResult:
    input_path: Path
    output_path: Path
    input_size: int
    output_size: int
    output_format: OutputFormat
    quality: int
    lossless: bool
    warnings: tuple[str, ...] = ()

    @property
    def bytes_saved(self) -> int:
        return self.input_size - self.output_size

    @property
    def savings_percent(self) -> float:
        if self.input_size == 0:
            return 0.0
        return (self.bytes_saved / self.input_size) * 100.0
