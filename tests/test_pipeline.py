from pathlib import Path

import pytest
from PIL import Image

from chibi_compressor.errors import CompressionError
from chibi_compressor.models import CompressionOptions, OutputFormat
from chibi_compressor.pipeline import compress_file

from .conftest import write_gradient_png


def test_compress_file_writes_valid_output(tmp_path: Path) -> None:
    input_path = write_gradient_png(tmp_path / "input.png")
    output_path = tmp_path / "output.webp"
    options = CompressionOptions(output_format=OutputFormat.WEBP, quality=75)

    result = compress_file(input_path, output_path, options)

    assert output_path.exists()
    assert result.input_size == input_path.stat().st_size
    assert result.output_size == output_path.stat().st_size
    assert result.output_size > 0
    with Image.open(output_path) as decoded:
        assert decoded.format == "WEBP"


def test_existing_output_is_not_overwritten_by_default(tmp_path: Path) -> None:
    input_path = write_gradient_png(tmp_path / "input.png")
    output_path = tmp_path / "output.webp"
    output_path.write_bytes(b"existing")
    options = CompressionOptions(output_format=OutputFormat.WEBP)

    with pytest.raises(CompressionError, match="output already exists"):
        compress_file(input_path, output_path, options)

    assert output_path.read_bytes() == b"existing"


def test_output_cannot_replace_input(tmp_path: Path) -> None:
    input_path = write_gradient_png(tmp_path / "input.png")
    options = CompressionOptions(output_format=OutputFormat.WEBP, overwrite=True)

    with pytest.raises(CompressionError, match="must not overwrite the input"):
        compress_file(input_path, input_path, options)


def test_keep_metadata_preserves_exif_except_orientation(tmp_path: Path) -> None:
    input_path = tmp_path / "oriented.jpg"
    image = Image.new("RGB", (2, 1), (200, 20, 30))
    exif = image.getexif()
    exif[271] = "TestCam"
    exif[274] = 6
    image.save(input_path, exif=exif)
    output_path = tmp_path / "compressed.jpg"
    options = CompressionOptions(
        output_format=OutputFormat.JPEG,
        quality=90,
        keep_metadata=True,
    )

    compress_file(input_path, output_path, options)

    with Image.open(output_path) as decoded:
        output_exif = decoded.getexif()
        assert decoded.size == (1, 2)
        assert output_exif.get(271) == "TestCam"
        assert 274 not in output_exif


def test_metadata_is_stripped_by_default(tmp_path: Path) -> None:
    input_path = tmp_path / "metadata.jpg"
    image = Image.new("RGB", (8, 8), (20, 30, 40))
    exif = image.getexif()
    exif[271] = "TestCam"
    image.save(input_path, exif=exif)
    output_path = tmp_path / "compressed.jpg"

    compress_file(
        input_path,
        output_path,
        CompressionOptions(output_format=OutputFormat.JPEG, quality=90),
    )

    with Image.open(output_path) as decoded:
        assert 271 not in decoded.getexif()


def test_webp_input_is_supported(tmp_path: Path) -> None:
    input_path = tmp_path / "input.webp"
    Image.new("RGB", (24, 24), (80, 120, 160)).save(input_path)
    output_path = tmp_path / "output.png"

    result = compress_file(
        input_path,
        output_path,
        CompressionOptions(output_format=OutputFormat.PNG),
    )

    assert result.output_size > 0
    with Image.open(output_path) as decoded:
        assert decoded.format == "PNG"
