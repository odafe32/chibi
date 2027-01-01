from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageOps, UnidentifiedImageError

from .errors import InputFileError

ORIENTATION_TAG = 274


@dataclass(frozen=True)
class ImageAsset:
    image: Image.Image
    source_format: str
    exif_bytes: bytes | None
    icc_profile: bytes | None
    warnings: tuple[str, ...] = ()


def _metadata_without_orientation(image: Image.Image) -> tuple[bytes | None, str | None]:
    try:
        original_exif = image.getexif()
        if not original_exif:
            return None, None
        exif = Image.Exif()
        exif.load(original_exif.tobytes())
        exif.pop(ORIENTATION_TAG, None)
        if not exif:
            return None, None
        return exif.tobytes(), None
    except Exception as exc:
        return None, f"EXIF metadata could not be preserved and will be stripped: {exc}"


def load_image(input_path: Path) -> ImageAsset:
    if not input_path.exists():
        raise InputFileError(f"input does not exist: {input_path}")
    if not input_path.is_file():
        raise InputFileError(f"input is not a file: {input_path}")

    try:
        with Image.open(input_path) as source:
            if getattr(source, "is_animated", False) or getattr(source, "n_frames", 1) > 1:
                raise InputFileError(
                    f"animated or multi-frame images are not supported yet: {input_path}"
                )
            source.load()
            source_format = source.format or input_path.suffix.lstrip(".").upper()
            exif_bytes, metadata_warning = _metadata_without_orientation(source)
            icc_value = source.info.get("icc_profile")
            icc_profile = icc_value if isinstance(icc_value, bytes) else None
            image = ImageOps.exif_transpose(source).copy()
            image.info.clear()
    except UnidentifiedImageError as exc:
        raise InputFileError(f"unsupported or invalid image: {input_path}") from exc
    except OSError as exc:
        raise InputFileError(f"could not read image {input_path}: {exc}") from exc

    warnings = (metadata_warning,) if metadata_warning else ()
    return ImageAsset(
        image=image,
        source_format=source_format,
        exif_bytes=exif_bytes,
        icc_profile=icc_profile,
        warnings=warnings,
    )
