import shutil

import pymupdf as fitz
import pytest

from app import ocr
from app.converters import to_pdf

pytestmark = pytest.mark.ocr

needs_tesseract = pytest.mark.skipif(
    not (ocr.tess or shutil.which("tesseract")), reason="Tesseract not installed"
)


@needs_tesseract
def test_ocr_makes_text_searchable(tmp_path, samples):
    src = tmp_path / "hello.png"
    src.write_bytes(samples["png"]("HELLO DOCFLOW"))
    pdf, _ = to_pdf(src, tmp_path)
    out = tmp_path / "hello_ocr.pdf"

    pages = ocr.make_searchable(pdf, out)

    assert pages == 1
    assert "HELLO" in fitz.open(out)[0].get_text().upper()
