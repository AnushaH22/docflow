import zipfile
from pathlib import Path

import pymupdf as fitz

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp"}
FILE_EXTS = IMAGE_EXTS | {".pdf"}
SUPPORTED = FILE_EXTS | {".zip"}

MAX_ZIP_FILES = 50
MAX_ZIP_BYTES = 200 * 1024 * 1024  # 200 MB uncompressed


def _single_to_pdf(src: Path) -> fitz.Document:
    """Open one image or PDF and return it as a PDF document."""
    ext = src.suffix.lower()
    if ext == ".pdf":
        return fitz.open(src)
    if ext in IMAGE_EXTS:
        img = fitz.open(src)
        return fitz.open("pdf", img.convert_to_pdf())
    raise ValueError(f"Unsupported file type: {ext}")


def _zip_to_pdf(src: Path, out_dir: Path) -> fitz.Document:
    """Extract supported files from a ZIP and merge them into one PDF."""
    extract_dir = out_dir / "unzipped"
    extract_dir.mkdir(exist_ok=True)

    with zipfile.ZipFile(src) as zf:
        members = [
            m for m in zf.infolist()
            if not m.is_dir()
            and not Path(m.filename).name.startswith(("._", "~$"))
            and Path(m.filename).suffix.lower() in FILE_EXTS
        ]
        if not members:
            raise ValueError("ZIP contains no supported files")
        if len(members) > MAX_ZIP_FILES:
            raise ValueError(f"ZIP has more than {MAX_ZIP_FILES} files")
        if sum(m.file_size for m in members) > MAX_ZIP_BYTES:
            raise ValueError("ZIP is too large when extracted")

        merged = fitz.open()
        for i, m in enumerate(sorted(members, key=lambda m: m.filename.lower())):
            # Write with a safe flat name (prevents path traversal / "zip slip")
            target = extract_dir / f"{i:03d}_{Path(m.filename).name}"
            target.write_bytes(zf.read(m))
            merged.insert_pdf(_single_to_pdf(target))
    return merged


def to_pdf(src: Path, out_dir: Path) -> Path:
    """Convert a supported file (image, PDF or ZIP) to a single PDF."""
    out = out_dir / f"{src.stem}.pdf"
    if src.suffix.lower() == ".zip":
        doc = _zip_to_pdf(src, out_dir)
    else:
        doc = _single_to_pdf(src)
    doc.save(out)
    return out
