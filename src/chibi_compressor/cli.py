from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from . import __version__
from .errors import CompressorError, InputFileError
from .formats import (
    ACCEPTED_EXTENSIONS,
    CANONICAL_EXTENSIONS,
    SUPPORTED_INPUT_EXTENSIONS,
    encoder_available,
)
from .models import CompressionOptions, CompressionResult, OutputFormat
from .pipeline import compress_file

ALL_OUTPUT_EXTENSIONS = {
    extension for extensions in ACCEPTED_EXTENSIONS.values() for extension in extensions
}


def quality_value(raw_value: str) -> int:
    try:
        value = int(raw_value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("quality must be an integer") from exc
    if not 1 <= value <= 100:
        raise argparse.ArgumentTypeError("quality must be between 1 and 100")
    return value


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="chibi",
        description="Compress images with modern codecs while preserving visual quality.",
    )
    parser.add_argument("inputs", nargs="+", type=Path, help="image files or directories")
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        help="output directory, or an output file when compressing one image",
    )
    parser.add_argument(
        "--format",
        choices=[item.value for item in OutputFormat],
        default=OutputFormat.AUTO.value,
        help="output format (default: auto)",
    )
    parser.add_argument(
        "--quality",
        type=quality_value,
        default=80,
        help="lossy quality from 1 to 100 (default: 80; ignored by PNG)",
    )
    parser.add_argument(
        "--lossless",
        action="store_true",
        help="use lossless encoding where the output format supports it",
    )
    parser.add_argument(
        "--keep-metadata",
        action="store_true",
        help="preserve supported EXIF metadata; orientation is normalized first",
    )
    parser.add_argument(
        "--recursive",
        action="store_true",
        help="scan input directories recursively",
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="replace existing output files, never input images",
    )
    parser.add_argument(
        "--suffix",
        default=".chibi",
        help="suffix inserted before the output extension (default: .chibi)",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def select_concrete_format(requested: OutputFormat, lossless: bool) -> OutputFormat:
    if requested != OutputFormat.AUTO:
        return requested
    if lossless:
        if encoder_available(OutputFormat.WEBP):
            return OutputFormat.WEBP
        return OutputFormat.PNG
    if encoder_available(OutputFormat.AVIF):
        return OutputFormat.AVIF
    if encoder_available(OutputFormat.WEBP):
        return OutputFormat.WEBP
    if encoder_available(OutputFormat.JPEG):
        return OutputFormat.JPEG
    return OutputFormat.PNG


def expand_inputs(inputs: Sequence[Path], recursive: bool) -> list[Path]:
    files: list[Path] = []
    seen: set[str] = set()

    def add_file(path: Path) -> None:
        key = str(path.resolve()).casefold()
        if key not in seen:
            seen.add(key)
            files.append(path)

    for input_path in inputs:
        if input_path.is_file():
            add_file(input_path)
            continue
        if input_path.is_dir():
            iterator = input_path.rglob("*") if recursive else input_path.iterdir()
            matches = sorted(
                path
                for path in iterator
                if path.is_file() and path.suffix.lower() in SUPPORTED_INPUT_EXTENSIONS
            )
            if not matches:
                raise InputFileError(f"no supported images found in directory: {input_path}")
            for match in matches:
                add_file(match)
            continue
        raise InputFileError(f"input does not exist: {input_path}")

    return files


def resolve_output_path(
    input_path: Path,
    output: Path | None,
    output_format: OutputFormat,
    single_file: bool,
    suffix: str,
) -> Path:
    extension = CANONICAL_EXTENSIONS[output_format]
    generated_name = f"{input_path.stem}{suffix}{extension}"

    if output is None:
        return input_path.with_name(generated_name)

    if output.exists() and output.is_dir():
        return output / generated_name

    output_extension = output.suffix.lower()
    if output_extension in ALL_OUTPUT_EXTENSIONS:
        if not single_file:
            raise InputFileError("--output must be a directory when compressing multiple images")
        if output_extension not in ACCEPTED_EXTENSIONS[output_format]:
            expected = " or ".join(sorted(ACCEPTED_EXTENSIONS[output_format]))
            raise InputFileError(
                f"output extension {output_extension} does not match {output_format}; use {expected}"
            )
        return output

    return output / generated_name


def unique_output_path(candidate: Path, used: set[str], protected: set[str]) -> Path:
    unique = candidate
    counter = 2
    while (key := str(unique.resolve()).casefold()) in used or key in protected:
        unique = candidate.with_name(f"{candidate.stem}-{counter}{candidate.suffix}")
        counter += 1
    used.add(str(unique.resolve()).casefold())
    return unique


def format_bytes(size: int) -> str:
    if size < 1024:
        return f"{size} B"
    value = float(size)
    for unit in ("KiB", "MiB", "GiB"):
        value /= 1024.0
        if value < 1024.0:
            return f"{value:.1f} {unit}"
    return f"{value:.1f} TiB"


def result_line(result: CompressionResult) -> str:
    if result.bytes_saved > 0:
        change = f"{result.savings_percent:.1f}% smaller"
    elif result.bytes_saved < 0:
        change = f"{abs(result.savings_percent):.1f}% larger"
    else:
        change = "no size change"
    mode = "lossless" if result.lossless else f"q{result.quality}"
    return (
        f"{result.input_path} -> {result.output_path}: "
        f"{format_bytes(result.input_size)} -> {format_bytes(result.output_size)} "
        f"({change}, {result.output_format.value}, {mode})"
    )


def run(args: argparse.Namespace, parser: argparse.ArgumentParser) -> int:
    if "\\" in args.suffix or "/" in args.suffix:
        parser.error("--suffix must not contain path separators")

    requested_format = OutputFormat(args.format)
    if requested_format == OutputFormat.JPEG and args.lossless:
        parser.error("JPEG does not support true lossless encoding")
    if requested_format == OutputFormat.AVIF and args.lossless:
        parser.error(
            "Pillow's AVIF encoder cannot guarantee bit-exact lossless output; "
            "use WebP or PNG"
        )

    concrete_format = select_concrete_format(requested_format, args.lossless)
    if not encoder_available(concrete_format):
        parser.error(f"{concrete_format.upper()} encoding is not available in this environment")

    options = CompressionOptions(
        output_format=concrete_format,
        quality=args.quality,
        lossless=args.lossless,
        keep_metadata=args.keep_metadata,
        overwrite=args.overwrite,
    )

    try:
        input_files = expand_inputs(args.inputs, recursive=args.recursive)
        single_file = len(input_files) == 1
        protected = {str(path.resolve()).casefold() for path in input_files}
        used_outputs: set[str] = set()
        jobs: list[tuple[Path, Path]] = []
        for input_path in input_files:
            candidate = resolve_output_path(
                input_path=input_path,
                output=args.output,
                output_format=concrete_format,
                single_file=single_file,
                suffix=args.suffix,
            )
            output_path = unique_output_path(candidate, used_outputs, protected - {str(input_path.resolve()).casefold()})
            jobs.append((input_path, output_path))
    except CompressorError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    results: list[CompressionResult] = []
    failures = 0
    for input_path, output_path in jobs:
        try:
            result = compress_file(input_path, output_path, options)
        except CompressorError as exc:
            failures += 1
            print(f"error: {input_path}: {exc}", file=sys.stderr)
            continue
        results.append(result)
        print(result_line(result))
        for warning in result.warnings:
            print(f"warning: {input_path}: {warning}", file=sys.stderr)

    if len(jobs) > 1:
        total_input = sum(result.input_size for result in results)
        total_output = sum(result.output_size for result in results)
        print(
            f"\nCompressed {len(results)}/{len(jobs)} images: "
            f"{format_bytes(total_input)} -> {format_bytes(total_output)}"
        )

    return 1 if failures else 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return run(args, parser)
    except KeyboardInterrupt:
        print("interrupted", file=sys.stderr)
        return 130
