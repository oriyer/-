import zipfile
from pathlib import Path

import pytest

from app.merge import safe_extract_zip, sort_slide_paths


def test_sort_slide_paths_numeric_then_alpha(tmp_path: Path) -> None:
    files = [
        tmp_path / "slide_10.html",
        tmp_path / "slide_2.html",
        tmp_path / "intro.html",
        tmp_path / "slide_1.html",
    ]
    for file in files:
        file.write_text("<html></html>")
    ordered = sort_slide_paths(files)
    assert [path.name for path in ordered] == [
        "slide_1.html",
        "slide_2.html",
        "slide_10.html",
        "intro.html",
    ]


def test_safe_extract_blocks_zip_slip(tmp_path: Path) -> None:
    zip_path = tmp_path / "evil.zip"
    with zipfile.ZipFile(zip_path, "w") as zf:
        zf.writestr("../evil.txt", "boom")
    with pytest.raises(ValueError):
        safe_extract_zip(zip_path, tmp_path / "out")
