# DocFlow

Turn images and scanned PDFs into searchable PDFs.

DocFlow is a small full-stack document pipeline: upload a file, it gets converted to PDF and run through OCR in the background, and you download a PDF you can search with Ctrl+F.

## Features

- Drag-and-drop upload with a live job status table
- Supports PNG, JPG, TIFF, BMP and PDF
- Background processing with per-job status, page count and timing
- Searchable PDF output via Tesseract OCR

## Tech stack

| Layer | Tools |
|---|---|
| Frontend | Next.js, React, TypeScript, Tailwind CSS |
| Backend | FastAPI, PyMuPDF, Pillow, pytesseract |
| OCR | Tesseract 5 |

## How it works

```
Upload ──► FastAPI /upload ──► background job
                                  │
                       convert to PDF (PyMuPDF)
                                  │
                        OCR each page (Tesseract)
                                  │
                      searchable PDF ──► /jobs/{id}/download
```

## Running locally

**Requirements:** Python 3.11+, Node 18+, [Tesseract OCR](https://github.com/UB-Mannheim/tesseract/wiki)

**Backend**
```bash
cd backend
python -m venv venv
venv\Scripts\activate        # macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```
API docs: http://127.0.0.1:8000/docs

If Tesseract isn't on your PATH, set `TESSERACT_CMD` to the full path of `tesseract.exe`.

**Frontend**
```bash
cd frontend
npm install
npm run dev
```
Open http://localhost:3000

## API

| Method | Route | Description |
|---|---|---|
| POST | `/upload` | Upload a file and start a job |
| GET | `/jobs` | List all jobs |
| GET | `/jobs/{id}` | Get job status |
| GET | `/jobs/{id}/download` | Download the searchable PDF |

## Roadmap

- [x] v0.1 – Upload, OCR, searchable PDF, web UI
- [ ] v0.2 – ZIP support, tests
- [ ] v0.3 – Persistent job store, Docker
- [ ] v1.0 – Deployed demo

## License

MIT
