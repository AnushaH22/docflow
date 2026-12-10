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

TARGET_DPI = 300
MAX_SIDE_PX = 5000        # longest side of the rendered page image
MIN_TEXT_CHARS = 20       # a page with at least this much text is already searchable


def page_dpi(page: fitz.Page, target_dpi: int = TARGET_DPI, max_side: int = MAX_SIDE_PX) -> int:
    """Use target_dpi, but lower it for oversized pages so the image stays manageable."""
    longest_inches = max(page.rect.width, page.rect.height) / 72
    return max(50, min(target_dpi, int(max_side / longest_inches)))


def has_text(page: fitz.Page) -> bool:
    return len(page.get_text("text").strip()) >= MIN_TEXT_CHARS


def make_searchable(pdf_in: Path, pdf_out: Path, dpi: int = TARGET_DPI) -> int:
    """OCR each page that has no text layer and merge into one searchable PDF.
    Pages that already contain text are copied as-is. Returns page count."""
    src = fitz.open(pdf_in)
    result = fitz.open()

    for i, page in enumerate(src):
        if has_text(page):
            result.insert_pdf(src, from_page=i, to_page=i)
            continue
        pix = page.get_pixmap(dpi=page_dpi(page, dpi))
        img = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
        page_pdf = pytesseract.image_to_pdf_or_hocr(img, extension="pdf")
        result.insert_pdf(fitz.open("pdf", page_pdf))

    result.save(pdf_out, garbage=3, deflate=True)
    return len(src)
