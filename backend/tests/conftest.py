import io
import shutil
import zipfile

import pymupdf as fitz
import pytest
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw

import app.main as main


# ---------- sample file builders ----------

def make_png(text: str = "HELLO DOCFLOW", size=(800, 200)) -> bytes:
    """White PNG with black text (large enough for OCR to read)."""
    img = Image.new("RGB", size, "white")
    draw = ImageDraw.Draw(img)
    try:
        from PIL import ImageFont
        font = ImageFont.load_default(size=60)
    except TypeError:  # older Pillow
        font = None
    draw.text((20, 60), text, fill="black", font=font)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def make_pdf(pages: int = 2) -> bytes:
    doc = fitz.open()
    for i in range(pages):
        page = doc.new_page()
        page.insert_text((72, 72), f"Page {i + 1}")
    return doc.tobytes()


def make_zip(files: dict[str, bytes]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        for name, data in files.items():
            zf.writestr(name, data)
    return buf.getvalue()


@pytest.fixture
def samples():
    return {"png": make_png, "pdf": make_pdf, "zip": make_zip}


# ---------- API client with isolated storage + fake OCR ----------

def fake_make_searchable(pdf_in, pdf_out, dpi=300):
    """Skip real OCR in fast tests: copy the PDF and return its page count."""
    shutil.copy(pdf_in, pdf_out)
    return len(fitz.open(pdf_out))


@pytest.fixture
def client(tmp_path, monkeypatch):
    uploads, outputs = tmp_path / "uploads", tmp_path / "outputs"
    uploads.mkdir()
    outputs.mkdir()
    monkeypatch.setattr(main, "UPLOADS", uploads)
    monkeypatch.setattr(main, "OUTPUTS", outputs)
    monkeypatch.setattr(main, "make_searchable", fake_make_searchable)
    main.JOBS.clear()
    main.OUTPUT_PATHS.clear()
    with TestClient(main.app) as c:
        yield c
