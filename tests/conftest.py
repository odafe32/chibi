from pathlib import Path

from PIL import Image


def write_gradient_png(path: Path, size: tuple[int, int] = (96, 64)) -> Path:
    width, height = size
    image = Image.new("RGB", size)
    pixels = image.load()
    for y in range(height):
        for x in range(width):
            pixels[x, y] = (
                int(255 * x / max(width - 1, 1)),
                int(255 * y / max(height - 1, 1)),
                int(255 * (x + y) / max(width + height - 2, 1)),
            )
    image.save(path)
    return path
