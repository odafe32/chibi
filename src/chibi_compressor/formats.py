from PIL import Image

from .models import OutputFormat

PIL_FORMAT_NAMES = {
    OutputFormat.AVIF: "AVIF",
    OutputFormat.WEBP: "WEBP",
    OutputFormat.JPEG: "JPEG",
    OutputFormat.PNG: "PNG",
}

CANONICAL_EXTENSIONS = {
    OutputFormat.AVIF: ".avif",
    OutputFormat.WEBP: ".webp",
    OutputFormat.JPEG: ".jpg",
    OutputFormat.PNG: ".png",
}

ACCEPTED_EXTENSIONS = {
    OutputFormat.AVIF: {".avif"},
    OutputFormat.WEBP: {".webp"},
    OutputFormat.JPEG: {".jpg", ".jpeg"},
    OutputFormat.PNG: {".png"},
}

SUPPORTED_INPUT_EXTENSIONS = {
    ".avif",
    ".bmp",
    ".gif",
    ".jpg",
    ".jpeg",
    ".png",
    ".tif",
    ".tiff",
    ".webp",
}


def encoder_available(output_format: OutputFormat) -> bool:
    Image.init()
    format_name = PIL_FORMAT_NAMES.get(output_format)
    return format_name in Image.SAVE if format_name else False
