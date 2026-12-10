# DocFlow

![tests](https://github.com/AnushaH22/docflow/actions/workflows/tests.yml/badge.svg)
![license](https://img.shields.io/badge/license-MIT-blue)

Turn scans and images into searchable PDFs, then ask questions and jump to the page with the answer.

![DocFlow screenshot](docs/screenshot.png)

## Features

- **Searchable PDFs.** Upload PNG, JPG, TIFF, BMP, PDF or ZIP files. DocFlow runs OCR and returns a PDF you can search, select and copy.
- **Ask your documents.** Ask a question and get the best-matching sentence with a link to its page.
- **Smart processing.** Pages that already contain text skip OCR, and oversized pages are rendered at a safe size.
- **ZIP bundles.** Supported files inside a ZIP are merged into one PDF. Unsupported files are skipped and reported.
- **Clean UI.** Drag-and-drop upload, live job status and a light/dark theme.

## How it works

```
Upload ──► FastAPI ──► background job
                          │
              convert to PDF (PyMuPDF)
                          │
         OCR pages without text (Tesseract)
                          │
       split into sentences ──► TF-IDF index
                          │
   /download ◄── searchable PDF     /ask ◄── question
                                          └─► best sentence + page
```

## Tech stack

| Layer | Tools |
|---|---|
| Frontend | Next.js, React, TypeScript, Tailwind CSS |
| Backend | FastAPI, PyMuPDF, Pillow |
| OCR | Tesseract 5 (pytesseract) |
| Search | scikit-learn (TF-IDF, cosine similarity) |
| Testing | pytest, GitHub Actions |

## Running locally

**Requirements:** Python 3.11+, Node.js 18+, [Tesseract OCR](https://github.com/UB-Mannheim/tesseract/wiki)

**Backend**
```bash
cd backend
python -m venv venv
venv\Scripts\activate          # macOS/Linux: source venv/bin/activate
pip install -r requirements-dev.txt
python -m pytest
uvicorn app.main:app --reload
```
API docs: http://127.0.0.1:8000/docs. If Tesseract isn't on your PATH, set `TESSERACT_CMD` to the full path of the executable.

**Frontend**
```bash
cd frontend
npm install
echo NEXT_PUBLIC_API_URL=http://127.0.0.1:8000 > .env.local
npm run dev
```
Open http://localhost:3000.

## API

| Method | Route | Description |
|---|---|---|
| POST | `/upload` | Upload a file and start a job |
| GET | `/jobs` | List all jobs |
| GET | `/jobs/{id}` | Job status, page count, timing and index status |
| GET | `/jobs/{id}/download` | Download the searchable PDF (`?inline=1` to open in the browser) |
| POST | `/jobs/{id}/ask` | Ask a question; returns the best sentence and page citations |

## Performance

An 18-page PDF with oversized pages (about 18 times the width and height of A4):

| Version | Time | Why |
|---|---|---|
| Before | 387.7 s | Every page rendered at 300 DPI, about 2.9 billion pixels per page, before OCR |
| After | **0.3 s** | Pages that already contain text skip OCR; oversized pages are rendered with a pixel cap |

Normal A4 scans still use 300 DPI, so OCR quality is unchanged.

## Evaluating Q&A

The test suite includes a small evaluation set (`backend/tests/test_rag.py`) that checks each question returns the expected page and sentence.

| Question type | Example | Result with TF-IDF |
|---|---|---|
| Shares words with the text | Which framework powers the backend? | ✅ Correct page and sentence |
| Single keyword | create | ✅ Correct bullet point |
| Unrelated | What is the capital of France? | ✅ No answer, rather than a wrong one |
| Same meaning, different words | What technology is the UI built with? | ❌ No answer |

## Known limitations

- **Keyword search, not meaning.** TF-IDF only matches words that appear in the document. Semantic embeddings are planned.
- **Answers are extracted, not generated.** DocFlow returns a sentence from the document, so it can't combine information from several places.
- **Data is kept in memory.** Jobs and the search index are lost when the server restarts.
- **OCR noise on slides.** Icons and bullet symbols can be read as stray letters.

## Roadmap

- [x] v0.1 – Upload, OCR, searchable PDF, web UI
- [x] v0.2 – ZIP support, tests
- [x] v0.3 – Ask your documents with page citations, smarter OCR, CI
- [ ] v0.4 – Docker and a deployed demo
- [ ] v0.5 – Semantic search with an evaluation comparison against TF-IDF
- [ ] v0.6 – Persistent storage for jobs and the search index

## License

MIT
