from pathlib import Path

import pytest
from PIL import Image

from chibi_compressor.errors import InputFileError
from chibi_compressor.image_io import ORIENTATION_TAG, load_image


def test_load_image_applies_exif_orientation(tmp_path: Path) -> None:
    input_path = tmp_path / "oriented.jpg"
    image = Image.new("RGB", (2, 1), (255, 0, 0))
    exif = image.getexif()
    exif[ORIENTATION_TAG] = 6
    image.save(input_path, exif=exif)

    asset = load_image(input_path)

    assert asset.image.size == (1, 2)
    if asset.exif_bytes is not None:
        parsed_exif = Image.Exif()
        parsed_exif.load(asset.exif_bytes)
        assert ORIENTATION_TAG not in parsed_exif


def test_invalid_image_has_clear_error(tmp_path: Path) -> None:
    input_path = tmp_path / "not-an-image.png"
    input_path.write_bytes(b"not an image")

    with pytest.raises(InputFileError, match="unsupported or invalid image"):
        load_image(input_path)


def test_missing_image_has_clear_error(tmp_path: Path) -> None:
    with pytest.raises(InputFileError, match="input does not exist"):
        load_image(tmp_path / "missing.png")


def test_animated_images_are_rejected_explicitly(tmp_path: Path) -> None:
    input_path = tmp_path / "animated.gif"
    first = Image.new("RGB", (8, 8), (255, 0, 0))
    second = Image.new("RGB", (8, 8), (0, 0, 255))
    first.save(input_path, save_all=True, append_images=[second], duration=50, loop=0)

    with pytest.raises(InputFileError, match="animated or multi-frame"):
        load_image(input_path)
