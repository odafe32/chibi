from pathlib import Path

import pytest
from PIL import Image

from chibi_compressor.cli import main

from .conftest import write_gradient_png


def test_cli_compresses_single_file(tmp_path: Path, capsys) -> None:
    input_path = write_gradient_png(tmp_path / "photo.png")

    exit_code = main([str(input_path), "--format", "webp", "--quality", "70"])

    output_path = tmp_path / "photo.chibi.webp"
    assert exit_code == 0
    assert output_path.exists()
    captured = capsys.readouterr()
    assert "photo.png ->" in captured.out
    assert "webp" in captured.out
    with Image.open(output_path) as decoded:
        assert decoded.format == "WEBP"


def test_cli_compresses_directory_as_batch(tmp_path: Path) -> None:
    input_directory = tmp_path / "inputs"
    input_directory.mkdir()
    write_gradient_png(input_directory / "one.png")
    Image.new("RGB", (24, 24), (30, 80, 140)).save(input_directory / "two.jpg")
    output_directory = tmp_path / "outputs"

    exit_code = main(
        [str(input_directory), "-o", str(output_directory), "--format", "webp", "--quality", "70"]
    )

    assert exit_code == 0
    assert (output_directory / "one.chibi.webp").exists()
    assert (output_directory / "two.chibi.webp").exists()


def test_cli_reports_missing_input(tmp_path: Path, capsys) -> None:
    exit_code = main([str(tmp_path / "missing.png")])

    assert exit_code == 2
    captured = capsys.readouterr()
    assert "input does not exist" in captured.err


def test_cli_batch_continues_after_invalid_file(tmp_path: Path, capsys) -> None:
    input_directory = tmp_path / "inputs"
    input_directory.mkdir()
    write_gradient_png(input_directory / "valid.png")
    (input_directory / "invalid.png").write_bytes(b"not an image")
    output_directory = tmp_path / "outputs"

    exit_code = main([str(input_directory), "-o", str(output_directory), "--format", "webp"])

    assert exit_code == 1
    assert (output_directory / "valid.chibi.webp").exists()
    captured = capsys.readouterr()
    assert "unsupported or invalid image" in captured.err


def test_cli_rejects_lossless_jpeg(capsys) -> None:
    with pytest.raises(SystemExit) as exc_info:
        main(["input.png", "--format", "jpeg", "--lossless"])

    assert exc_info.value.code == 2
    assert "does not support true lossless" in capsys.readouterr().err
