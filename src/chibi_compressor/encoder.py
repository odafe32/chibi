import io
from typing import Any

from PIL import Image

from .errors import CompressionError, UnsupportedOutputFormatError
from .formats import PIL_FORMAT_NAMES, encoder_available
from .image_io import ImageAsset
from .models import CompressionOptions, OutputFormat


def has_alpha(image: Image.Image) -> bool:
    return image.mode in {"RGBA", "LA"} or (image.mode == "P" and "transparency" in image.info)


def flatten_alpha(image: Image.Image) -> Image.Image:
    if not has_alpha(image):
        return image.convert("RGB")
    rgba = image.convert("RGBA")
    background = Image.new("RGBA", rgba.size, (255, 255, 255, 255))
    background.alpha_composite(rgba)
    return background.convert("RGB")


def prepare_image(
    asset: ImageAsset, output_format: OutputFormat
) -> tuple[Image.Image, list[str]]:
    image = asset.image
    warnings: list[str] = list(asset.warnings)

    if output_format == OutputFormat.JPEG:
        if has_alpha(image):
            warnings.append("JPEG does not support transparency; alpha was flattened onto white")
            image = flatten_alpha(image)
        elif image.mode not in {"RGB", "L"}:
            image = image.convert("RGB")
    elif output_format in {OutputFormat.AVIF, OutputFormat.WEBP}:
        if image.mode not in {"RGB", "RGBA"}:
            target_mode = "RGBA" if has_alpha(image) else "RGB"
            image = image.convert(target_mode)
    elif output_format == OutputFormat.PNG and image.mode in {"CMYK", "YCbCr"}:
        image = image.convert("RGB")

    return image, warnings


def _base_save_kwargs(
    asset: ImageAsset,
    output_format: OutputFormat,
    options: CompressionOptions,
) -> dict[str, Any]:
    kwargs: dict[str, Any] = {}
    if asset.icc_profile:
        kwargs["icc_profile"] = asset.icc_profile
    if (
        options.keep_metadata
        and asset.exif_bytes
        and output_format in {
            OutputFormat.AVIF,
            OutputFormat.JPEG,
            OutputFormat.PNG,
            OutputFormat.WEBP,
        }
    ):
        kwargs["exif"] = asset.exif_bytes
    return kwargs


def encode_image(
    asset: ImageAsset,
    output_format: OutputFormat,
    options: CompressionOptions,
) -> tuple[bytes, tuple[str, ...]]:
    if output_format == OutputFormat.AUTO:
        raise UnsupportedOutputFormatError("automatic output selection must happen before encoding")
    if output_format == OutputFormat.JPEG and options.lossless:
        raise UnsupportedOutputFormatError("JPEG does not support true lossless encoding")
    if output_format == OutputFormat.AVIF and options.lossless:
        raise UnsupportedOutputFormatError(
            "Pillow's AVIF encoder cannot guarantee bit-exact lossless output; "
            "use WebP or PNG for lossless compression"
        )
    if not encoder_available(output_format):
        raise UnsupportedOutputFormatError(
            f"{output_format.upper()} encoding is not available in this Pillow installation"
        )

    image, warnings = prepare_image(asset, output_format)
    kwargs = _base_save_kwargs(asset, output_format, options)

    if output_format == OutputFormat.AVIF:
        kwargs.update({"quality": options.quality, "speed": 4})
    elif output_format == OutputFormat.WEBP:
        kwargs.update({"quality": options.quality, "method": 6})
        if options.lossless:
            kwargs.update({"lossless": True, "exact": True})
    elif output_format == OutputFormat.JPEG:
        kwargs.update({"quality": options.quality, "optimize": True, "progressive": True})
    elif output_format == OutputFormat.PNG:
        kwargs.update({"optimize": True, "compress_level": 9})

    buffer = io.BytesIO()
    try:
        image.save(buffer, format=PIL_FORMAT_NAMES[output_format], **kwargs)
    except Exception as exc:
        raise CompressionError(
            f"failed to encode image as {output_format.upper()}: {exc}"
        ) from exc
    return buffer.getvalue(), tuple(warnings)
