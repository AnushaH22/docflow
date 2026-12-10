"""Tests and a small evaluation set for document Q&A (TF-IDF retrieval)."""
import pymupdf
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.rag import INDEX, index_pdf, search, split_sentences, split_text
from app.rag_api import router

FILLER = (
    "Lorem Ipsum is simply dummy text of the printing and typesetting industry. "
    "It is a long established fact that a reader will be distracted by the readable content "
    "of a page when looking at its layout. "
)
PAGES = [
    "DocFlow is a document processing application that converts scanned documents into searchable PDFs. " + FILLER * 3,
    FILLER * 2 + "The project uses FastAPI for backend processing and Next.js for its frontend interface. " + FILLER * 2,
    FILLER + "The next development milestone is implementing document search with page-level citations. " + FILLER,
]
SLIDE = ["SMART FORMS", "Split long forms into sections", "Create conditional question paths",
         "Review individual responses"]


@pytest.fixture
def indexed(tmp_path):
    doc = pymupdf.open()
    for text in PAGES:
        page = doc.new_page()
        page.insert_textbox(pymupdf.Rect(50, 50, 550, 800), text, fontsize=10)
    doc.new_page().insert_text((50, 60), "\n".join(SLIDE), fontsize=11)
    path = tmp_path / "sample.pdf"
    doc.save(path)
    assert index_pdf("job1", path) > 0
    yield "job1"
    INDEX.pop("job1", None)


# ---------- Evaluation set ----------
# (question, expected page, phrase the answer must contain)
EVAL = [
    ("Which framework powers the backend?", 2, "FastAPI"),
    ("What is used for the frontend?", 2, "Next.js"),
    ("What is the next development milestone?", 3, "milestone"),
    ("What does DocFlow convert scanned documents into?", 1, "searchable PDFs"),
    ("create", 4, "Create conditional question paths"),
]


@pytest.mark.parametrize("question,page,phrase", EVAL)
def test_eval_answers(indexed, question, page, phrase):
    results = search(indexed, question)
    assert results, f"No answer for: {question}"
    assert results[0]["page"] == page
    assert phrase in results[0]["snippet"]


@pytest.mark.parametrize("question", ["What is the capital of France?", "qwerty asdf", "What is it?"])
def test_unrelated_questions_return_nothing(indexed, question):
    assert search(indexed, question) == []


# ---------- Behaviour ----------

def test_answers_are_single_short_sentences(indexed):
    for question, *_ in EVAL:
        snippet = search(indexed, question)[0]["snippet"]
        assert len(snippet.split()) <= 45
        assert "Lorem" not in snippet


def test_results_sorted_and_unique(indexed):
    results = search(indexed, "Lorem Ipsum layout", top_k=5)
    scores = [r["score"] for r in results]
    assert scores == sorted(scores, reverse=True)
    snippets = [r["snippet"].lower() for r in results]
    assert len(snippets) == len(set(snippets))


def test_line_breaks_split_bullets():
    assert split_sentences("Split long forms into sections\nCreate conditional question paths") == [
        "Split long forms into sections", "Create conditional question paths"]


def test_chunks_never_cut_sentences():
    text = " ".join(f"Sentence number {i} has exactly seven words." for i in range(40))
    for chunk in split_text(text, max_words=30):
        for sentence in chunk.split("\n"):
            assert sentence.endswith(".")


def test_unknown_job_raises():
    with pytest.raises(KeyError):
        search("missing", "anything")


# ---------- API ----------

def test_ask_endpoint(indexed):
    app = FastAPI()
    app.include_router(router)
    client = TestClient(app)

    res = client.post(f"/jobs/{indexed}/ask", json={"question": "Which framework powers the backend?"})
    assert res.status_code == 200
    body = res.json()
    assert body["page"] == 2 and "FastAPI" in body["answer"]

    assert client.post("/jobs/nope/ask", json={"question": "anything"}).status_code == 404
    assert client.post(f"/jobs/{indexed}/ask", json={"question": "hi"}).status_code == 422
