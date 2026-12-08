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


def _zip_to_pdf(src: Path, out_dir: Path) -> tuple[fitz.Document, list[str]]:
    """Extract supported files from a ZIP and merge them into one PDF.
    Returns the merged PDF and the names of skipped (unsupported) files."""
    extract_dir = out_dir / "unzipped"
    extract_dir.mkdir(exist_ok=True)

    with zipfile.ZipFile(src) as zf:
        files = [m for m in zf.infolist() if not m.is_dir()]
        skipped = [
            Path(m.filename).name for m in files
            if Path(m.filename).suffix.lower() not in FILE_EXTS
        ]
        members = [
            m for m in zf.infolist()
            if not m.is_dir()
            and not Path(m.filename).name.startswith(("._", "~$"))
            and Path(m.filename).suffix.lower() in FILE_EXTS
        ]
        if not members:
            allowed = ", ".join(sorted(FILE_EXTS))
            raise ValueError(
                f"ZIP has no supported files (found: {', '.join(skipped[:5]) or 'nothing'}). "
                f"Supported: {allowed}"
            )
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
    return merged, skipped


def to_pdf(src: Path, out_dir: Path) -> tuple[Path, list[str]]:
    """Convert a supported file (image, PDF or ZIP) to a single PDF.
    Returns the PDF path and any files skipped inside a ZIP."""
    out = out_dir / f"{src.stem}.pdf"
    skipped: list[str] = []
    if src.suffix.lower() == ".zip":
        doc, skipped = _zip_to_pdf(src, out_dir)
    else:
        doc = _single_to_pdf(src)
    doc.save(out)
    return out, skipped
