import os
import shutil
from pathlib import Path

import pymupdf as fitz
import pytesseract
from PIL import Image

# Find Tesseract: env var -> PATH -> common install folders
DEFAULT_PATHS = [
    r"C:\Program Files\Tesseract-OCR\tesseract.exe",
    os.path.expandvars(r"%LOCALAPPDATA%\Programs\Tesseract-OCR\tesseract.exe"),
    os.path.expanduser(r"~\Tesseract-OCR\tesseract.exe"),
]

tess = os.getenv("TESSERACT_CMD") or shutil.which("tesseract") or next(
    (p for p in DEFAULT_PATHS if os.path.exists(p)), None
)
if tess:
    pytesseract.pytesseract.tesseract_cmd = tess


def make_searchable(pdf_in: Path, pdf_out: Path, dpi: int = 300) -> int:
    """Render each page, OCR it, and merge into a searchable PDF. Returns page count."""
    src = fitz.open(pdf_in)
    result = fitz.open()

    for page in src:
        pix = page.get_pixmap(dpi=dpi)
        img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
        page_pdf = pytesseract.image_to_pdf_or_hocr(img, extension="pdf")
        result.insert_pdf(fitz.open("pdf", page_pdf))

    result.save(pdf_out, garbage=3, deflate=True)
    return len(src)