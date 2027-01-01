from pathlib import Path

from .encoder import encode_image
from .errors import CompressionError
from .image_io import load_image
from .models import CompressionOptions, CompressionResult, OutputFormat
from .storage import write_bytes_atomically


def compress_file(
    input_path: Path,
    output_path: Path,
    options: CompressionOptions,
) -> CompressionResult:
    if options.output_format == OutputFormat.AUTO:
        raise CompressionError("automatic output selection must be resolved before compression")

    try:
        if input_path.resolve() == output_path.resolve():
            raise CompressionError("output path must not overwrite the input image")
    except OSError as exc:
        raise CompressionError(f"could not resolve input/output paths: {exc}") from exc

    if output_path.exists() and not options.overwrite:
        raise CompressionError(f"output already exists: {output_path}")

    asset = load_image(input_path)
    encoded, warnings = encode_image(asset, options.output_format, options)
    write_bytes_atomically(output_path, encoded, overwrite=options.overwrite)

    return CompressionResult(
        input_path=input_path,
        output_path=output_path,
        input_size=input_path.stat().st_size,
        output_size=len(encoded),
        output_format=options.output_format,
        quality=options.quality,
        lossless=options.lossless,
        warnings=warnings,
    )
