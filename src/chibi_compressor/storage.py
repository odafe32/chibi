import os
from pathlib import Path
from uuid import uuid4

from .errors import CompressionError


def write_bytes_atomically(output_path: Path, data: bytes, overwrite: bool) -> None:
    if output_path.exists() and not overwrite:
        raise CompressionError(f"output already exists: {output_path}")

    try:
        output_path.parent.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise CompressionError(f"could not create output directory {output_path.parent}: {exc}") from exc

    temporary_path = output_path.with_name(f".{output_path.name}.{uuid4().hex}.tmp")
    try:
        temporary_path.write_bytes(data)
        os.replace(temporary_path, output_path)
    except OSError as exc:
        raise CompressionError(f"could not write output {output_path}: {exc}") from exc
    finally:
        try:
            temporary_path.unlink(missing_ok=True)
        except OSError:
            pass
