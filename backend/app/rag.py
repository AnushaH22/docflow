"""Offline TF-IDF retrieval with page-level citations and sentence-level answers."""
import re
from pathlib import Path

import pymupdf
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

# job_id -> (chunks, vectorizer, vectors)
INDEX: dict = {}

SENTENCE_END = re.compile(r"(?<=[.!?])\s+")
MAX_SNIPPET_WORDS = 40


def split_sentences(text: str) -> list[str]:
    """Split page text into sentences.
    Line breaks are kept as boundaries too, because slides, lists and OCR output
    often have no full stops, which would otherwise turn a page into one huge 'sentence'."""
    sentences = []
    for block in re.split(r"\n\s*\n", text):            # paragraphs
        lines = [" ".join(l.split()) for l in block.splitlines() if l.strip()]
        # Join wrapped lines back together when a line clearly continues the previous one
        merged: list[str] = []
        for line in lines:
            if merged and not re.search(r"[.!?:]$", merged[-1]) and line[:1].islower():
                merged[-1] += " " + line
            else:
                merged.append(line)
        for line in merged:
            sentences.extend(s.strip() for s in SENTENCE_END.split(line))
    return [s for s in sentences if len(s.split()) >= 3]


def split_text(text: str, max_words: int = 80) -> list[str]:
    """Group whole sentences into chunks of about max_words (never cuts a sentence)."""
    chunks, current, count = [], [], 0
    for sentence in split_sentences(text):
        n = len(sentence.split())
        if current and count + n > max_words:
            chunks.append("\n".join(current))
            current, count = [], 0
        current.append(sentence)
        count += n
    if current:
        chunks.append("\n".join(current))
    return chunks


def _normalize(text: str) -> str:
    return re.sub(r"\W+", " ", text.lower()).strip()


def _trim(snippet: str, question_terms: set[str], max_words: int = MAX_SNIPPET_WORDS) -> str:
    """Shorten very long snippets to a window around the first matching word."""
    words = snippet.split()
    if len(words) <= max_words:
        return snippet
    hit = next((i for i, w in enumerate(words) if _normalize(w) in question_terms), 0)
    start = max(0, min(hit - max_words // 4, len(words) - max_words))
    window = " ".join(words[start:start + max_words])
    return ("… " if start > 0 else "") + window + (" …" if start + max_words < len(words) else "")


def index_pdf(job_id: str, pdf_path: Path) -> int:
    chunks = []
    with pymupdf.open(pdf_path) as doc:
        for page_number, page in enumerate(doc, start=1):
            for text in split_text(page.get_text("text")):
                chunks.append({"page": page_number, "text": text})
    if not chunks:
        INDEX[job_id] = ([], None, None)
        return 0
    vectorizer = TfidfVectorizer(stop_words="english")
    try:
        vectors = vectorizer.fit_transform([c["text"] for c in chunks])
    except ValueError:  # e.g. only stop words
        INDEX[job_id] = ([], None, None)
        return 0
    INDEX[job_id] = (chunks, vectorizer, vectors)
    return len(chunks)


def _best_sentence(vectorizer, question_vec, text: str) -> tuple[str, float]:
    sentences = text.split("\n")
    scores = cosine_similarity(question_vec, vectorizer.transform(sentences))[0]
    best = int(scores.argmax())
    return sentences[best], float(scores[best])


def search(job_id: str, question: str, top_k: int = 3) -> list[dict]:
    if job_id not in INDEX:
        raise KeyError("Document has not been indexed")
    chunks, vectorizer, vectors = INDEX[job_id]
    if not chunks or vectorizer is None:
        return []

    q = vectorizer.transform([question])
    terms = set(vectorizer.build_analyzer()(question))
    chunk_scores = cosine_similarity(q, vectors)[0]

    candidates = []
    for i in chunk_scores.argsort()[::-1][: top_k * 3]:
        if chunk_scores[i] <= 0:
            break
        sentence, score = _best_sentence(vectorizer, q, chunks[i]["text"])
        if score <= 0:
            continue
        candidates.append({
            "page": chunks[i]["page"],
            "snippet": _trim(sentence, terms),
            "score": round(score, 4),
        })

    candidates.sort(key=lambda c: c["score"], reverse=True)
    results, seen = [], set()
    for c in candidates:
        key = _normalize(c["snippet"])
        if key in seen:
            continue
        seen.add(key)
        results.append(c)
        if len(results) >= top_k:
            break
    return results
