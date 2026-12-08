import pymupdf as fitz
import pytest

from app.converters import to_pdf


def write(tmp_path, name, data):
    p = tmp_path / name
    p.write_bytes(data)
    return p


def test_png_becomes_one_page_pdf(tmp_path, samples):
    src = write(tmp_path, "img.png", samples["png"]())
    out, skipped = to_pdf(src, tmp_path)
    assert out.exists() and out.suffix == ".pdf"
    assert len(fitz.open(out)) == 1
    assert skipped == []


def test_pdf_keeps_page_count(tmp_path, samples):
    src = write(tmp_path, "doc.pdf", samples["pdf"](pages=3))
    out_dir = tmp_path / "out"
    out_dir.mkdir()
    out, _ = to_pdf(src, out_dir)
    assert len(fitz.open(out)) == 3


def test_unsupported_type_raises(tmp_path):
    src = write(tmp_path, "notes.txt", b"hello")
    with pytest.raises(ValueError, match="Unsupported"):
        to_pdf(src, tmp_path)


def test_zip_merges_files_in_name_order(tmp_path, samples):
    z = samples["zip"]({
        "b.pdf": samples["pdf"](pages=2),
        "a.png": samples["png"](),
    })
    src = write(tmp_path, "bundle.zip", z)
    out, skipped = to_pdf(src, tmp_path)
    doc = fitz.open(out)
    assert len(doc) == 3            # 1 (a.png) + 2 (b.pdf)
    assert "Page 1" in doc[1].get_text()  # b.pdf comes after a.png
    assert skipped == []


def test_zip_reports_skipped_files(tmp_path, samples):
    z = samples["zip"]({"a.png": samples["png"](), "data.json": b"{}"})
    src = write(tmp_path, "mixed.zip", z)
    _, skipped = to_pdf(src, tmp_path)
    assert skipped == ["data.json"]


def test_zip_with_no_supported_files_raises(tmp_path, samples):
    z = samples["zip"]({"data.json": b"{}", "app.msapp": b"x"})
    src = write(tmp_path, "bad.zip", z)
    with pytest.raises(ValueError, match="no supported files"):
        to_pdf(src, tmp_path)


def test_zip_path_traversal_is_blocked(tmp_path, samples):
    z = samples["zip"]({"../../evil.png": samples["png"]()})
    src = write(tmp_path, "evil.zip", z)
    work = tmp_path / "work"
    work.mkdir()
    to_pdf(src, work)
    # Nothing written outside the work folder
    assert not (tmp_path.parent / "evil.png").exists()
    assert list((work / "unzipped").iterdir())[0].name.endswith("evil.png")
