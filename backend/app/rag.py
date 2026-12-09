"""Offline TF-IDF retrieval with page-level citations and sentence-level answers."""
import re
from pathlib import Path

import pymupdf
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

# job_id -> (chunks, vectorizer, vectors)
INDEX: dict = {}

SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+")


def split_sentences(text: str) -> list[str]:
    text = " ".join(text.split())  # join lines broken by the PDF layout
    return [s.strip() for s in SENTENCE_SPLIT.split(text) if len(s.split()) >= 3]


def split_text(text: str, max_words: int = 80) -> list[str]:
    """Group whole sentences into chunks of about max_words.
    Chunks never cut a sentence in half."""
    chunks, current, count = [], [], 0
    for sentence in split_sentences(text):
        n = len(sentence.split())
        if current and count + n > max_words:
            chunks.append(" ".join(current))
            current, count = [], 0
        current.append(sentence)
        count += n
    if current:
        chunks.append(" ".join(current))
    return chunks


def _normalize(text: str) -> str:
    return re.sub(r"\W+", " ", text.lower()).strip()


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

    candidates = []
    for i in chunk_scores.argsort()[::-1][: top_k * 3]:
        if chunk_scores[i] <= 0:
            break
        snippet, sentence_score = _best_sentences(vectorizer, q, chunks[i]["text"], max_sentences)
        candidates.append({
            "page": chunks[i]["page"],
            "snippet": snippet,
            "score": round(sentence_score or float(chunk_scores[i]), 4),
        })

    # Best sentence first, so "answer" always matches the highest score
    candidates.sort(key=lambda c: c["score"], reverse=True)

    # Drop repeated sentences (same text on another page counts as a repeat)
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
