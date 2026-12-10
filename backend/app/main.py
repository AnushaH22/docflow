import time
import uuid
from pathlib import Path
import os
from fastapi import BackgroundTasks, FastAPI, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from .converters import SUPPORTED, to_pdf
from .ocr import make_searchable

#rag part comes here with its imports
from .rag import index_pdf
from .rag_api import router as rag_router

BASE = Path(__file__).resolve().parent.parent / "storage"
UPLOADS, OUTPUTS = BASE / "uploads", BASE / "outputs"
UPLOADS.mkdir(parents=True, exist_ok=True)
OUTPUTS.mkdir(parents=True, exist_ok=True)

app = FastAPI(title="DocFlow", version="0.2.0")
app.include_router(rag_router)
ALLOWED_ORIGINS = os.getenv("ALLOWED_ORIGINS", "http://localhost:3000").split(",")
MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB", "20"))
app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in ALLOWED_ORIGINS if o.strip()],
    allow_methods=["*"],
    allow_headers=["*"],
)

# In-memory job store (swap for Redis/Postgres later)
JOBS: dict[str, dict] = {}
OUTPUT_PATHS: dict[str, Path] = {}  # kept private, never returned by the API


def process(job_id: str, src: Path, original_name: str) -> None:
    job = JOBS[job_id]
    job["status"] = "processing"
    start = time.perf_counter()
    try:
        work_dir = OUTPUTS / job_id
        work_dir.mkdir(exist_ok=True)
        pdf, skipped = to_pdf(src, work_dir)
        if skipped:
            job["skipped"] = skipped
        final = work_dir / f"{Path(original_name).stem}_ocr.pdf"
        job["pages"] = make_searchable(pdf, final)
        job["chunks_indexed"] = index_pdf(job_id, final)
        OUTPUT_PATHS[job_id] = final
        job["output_name"] = final.name
        job["status"] = "done"
    except Exception as e:
        job["status"] = "failed"
        job["error"] = str(e)
    finally:
        job["seconds"] = round(time.perf_counter() - start, 2)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/upload")
async def upload(file: UploadFile, background: BackgroundTasks):
    ext = Path(file.filename).suffix.lower()
    if ext not in SUPPORTED:
        raise HTTPException(400, f"Unsupported type {ext}. Allowed: {sorted(SUPPORTED)}")

    job_id = uuid.uuid4().hex[:12]
    src = UPLOADS / f"{job_id}{ext}"
    data = await file.read()
    if len(data) > MAX_UPLOAD_MB * 1024 * 1024:
        raise HTTPException(413, f"File too large. Maximum size is {MAX_UPLOAD_MB} MB.")
    src.write_bytes(data)

    JOBS[job_id] = {"id": job_id, "filename": file.filename, "status": "queued"}
    background.add_task(process, job_id, src, file.filename)
    return JOBS[job_id]


@app.get("/jobs")
def list_jobs():
    return list(JOBS.values())


@app.get("/jobs/{job_id}")
def get_job(job_id: str):
    if job_id not in JOBS:
        raise HTTPException(404, "Job not found")
    return JOBS[job_id]


# In backend/app/main.py, replace the whole download() function with this.
# ?inline=1 opens the PDF in the browser (so #page=N links work);
# without it, the file downloads as before.

@app.get("/jobs/{job_id}/download")
def download(job_id: str, inline: bool = False):
    path = OUTPUT_PATHS.get(job_id)
    if not path or not path.exists():
        raise HTTPException(404, "Output not ready")
    return FileResponse(
        path,
        media_type="application/pdf",
        filename=path.name,
        content_disposition_type="inline" if inline else "attachment",
    )
