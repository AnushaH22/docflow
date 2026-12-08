from pathlib import Path
import pymupdf as fitz

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp"}
SUPPORTED = IMAGE_EXTS | {".pdf"}


def to_pdf(src: Path, out_dir: Path) -> Path:
    """Convert a supported file to PDF. Returns the PDF path."""
    ext = src.suffix.lower()
    out = out_dir / f"{src.stem}.pdf"

    if ext == ".pdf":
        out.write_bytes(src.read_bytes())
    elif ext in IMAGE_EXTS:
        img = fitz.open(src)
        pdf_bytes = img.convert_to_pdf()
        fitz.open("pdf", pdf_bytes).save(out)
    else:
        raise ValueError(f"Unsupported file type: {ext}")
    return out
