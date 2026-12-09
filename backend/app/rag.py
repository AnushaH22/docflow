"""Offline TF-IDF retrieval with page-level citations and sentence-level answers."""
import re
from pathlib import Path

import pymupdf
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

# job_id -> (chunks, vectorizer, vectors)
INDEX: dict = {}

SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+")


def split_text(text: str, max_words: int = 80, overlap: int = 20) -> list[str]:
    words = text.split()
    if not words:
        return []
    if max_words <= overlap:
        raise ValueError("max_words must exceed overlap")
    step = max_words - overlap
    return [" ".join(words[i:i + max_words]) for i in range(0, len(words), step)]


def split_sentences(text: str) -> list[str]:
    return [s.strip() for s in SENTENCE_SPLIT.split(text) if len(s.split()) >= 3]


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


def _best_sentences(vectorizer, question_vec, text: str, max_sentences: int) -> tuple[str, float]:
    """Pick the sentence(s) in a chunk that best match the question."""
    sentences = split_sentences(text)
    if not sentences:
        return text, 0.0
    scores = cosine_similarity(question_vec, vectorizer.transform(sentences))[0]
    ranked = [i for i in scores.argsort()[::-1][:max_sentences] if scores[i] > 0]
    if not ranked:
        return sentences[0], 0.0
    ranked.sort()  # keep original reading order
    return " ".join(sentences[i] for i in ranked), float(scores[ranked].max())


def search(job_id: str, question: str, top_k: int = 3, max_sentences: int = 1) -> list[dict]:
    if job_id not in INDEX:
        raise KeyError("Document has not been indexed")
    chunks, vectorizer, vectors = INDEX[job_id]
    if not chunks or vectorizer is None:
        return []

    q = vectorizer.transform([question])
    chunk_scores = cosine_similarity(q, vectors)[0]

    results, seen = [], set()
    for i in chunk_scores.argsort()[::-1]:
        if chunk_scores[i] <= 0 or len(results) >= top_k:
            break
        snippet, sentence_score = _best_sentences(vectorizer, q, chunks[i]["text"], max_sentences)
        key = (chunks[i]["page"], snippet)
        if key in seen:  # overlapping chunks can give the same sentence
            continue
        seen.add(key)
        results.append({
            "page": chunks[i]["page"],
            "snippet": snippet,
            "score": round(sentence_score or float(chunk_scores[i]), 4),
        })
    return results
