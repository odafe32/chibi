import io

import pytest
from PIL import Image

from chibi_compressor.encoder import encode_image
from chibi_compressor.errors import UnsupportedOutputFormatError
from chibi_compressor.formats import PIL_FORMAT_NAMES, encoder_available
from chibi_compressor.image_io import ImageAsset
from chibi_compressor.models import CompressionOptions, OutputFormat


def make_asset(image: Image.Image) -> ImageAsset:
    return ImageAsset(image=image, source_format="PNG", exif_bytes=None, icc_profile=None)


@pytest.mark.parametrize(
    "output_format",
    [OutputFormat.AVIF, OutputFormat.WEBP, OutputFormat.JPEG, OutputFormat.PNG],
)
def test_encode_supported_formats(output_format: OutputFormat) -> None:
    if not encoder_available(output_format):
        pytest.skip(f"{output_format} encoding is unavailable")

    image = Image.new("RGB", (32, 24), (120, 40, 200))
    options = CompressionOptions(output_format=output_format, quality=80)
    encoded, warnings = encode_image(make_asset(image), output_format, options)

    assert encoded
    assert warnings == ()
    with Image.open(io.BytesIO(encoded)) as decoded:
        assert decoded.format == PIL_FORMAT_NAMES[output_format]


def test_jpeg_flattens_alpha_with_warning() -> None:
    image = Image.new("RGBA", (16, 16), (255, 0, 0, 100))
    options = CompressionOptions(output_format=OutputFormat.JPEG, quality=80)

    encoded, warnings = encode_image(make_asset(image), OutputFormat.JPEG, options)

    assert encoded
    assert any("alpha was flattened" in warning for warning in warnings)
    with Image.open(io.BytesIO(encoded)) as decoded:
        assert decoded.mode == "RGB"


def test_lossless_jpeg_is_rejected() -> None:
    image = Image.new("RGB", (8, 8), (1, 2, 3))
    options = CompressionOptions(output_format=OutputFormat.JPEG, lossless=True)

    with pytest.raises(UnsupportedOutputFormatError, match="does not support true lossless"):
        encode_image(make_asset(image), OutputFormat.JPEG, options)


def test_lossless_avif_is_rejected_until_bit_exact_support_is_verified() -> None:
    image = Image.new("RGB", (8, 8), (1, 2, 3))
    options = CompressionOptions(output_format=OutputFormat.AVIF, lossless=True)

    with pytest.raises(UnsupportedOutputFormatError, match="cannot guarantee bit-exact lossless"):
        encode_image(make_asset(image), OutputFormat.AVIF, options)


def test_lossless_webp_round_trip_when_available() -> None:
    if not encoder_available(OutputFormat.WEBP):
        pytest.skip("WebP encoding is unavailable")

    image = Image.new("RGBA", (8, 8), (10, 20, 30, 128))
    options = CompressionOptions(output_format=OutputFormat.WEBP, lossless=True)
    encoded, _ = encode_image(make_asset(image), OutputFormat.WEBP, options)

    with Image.open(io.BytesIO(encoded)) as decoded:
        assert decoded.format == "WEBP"
        assert decoded.convert("RGBA").getpixel((0, 0)) == (10, 20, 30, 128)
