"""API route for document Q&A with page citations (extractive, no LLM)."""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from .rag import INDEX, search

router = APIRouter()


class AskRequest(BaseModel):
    question: str = Field(min_length=3, max_length=1000)
    top_k: int = Field(default=3, ge=1, le=10)


@router.post("/jobs/{job_id}/ask")
def ask_document(job_id: str, request: AskRequest):
    if job_id not in INDEX:
        raise HTTPException(status_code=404, detail="Document index not available. Upload the file again.")
    citations = search(job_id, request.question, top_k=request.top_k)
    best = citations[0] if citations else None
    return {
        "job_id": job_id,
        "question": request.question,
        "answer": best["snippet"] if best else None,
        "page": best["page"] if best else None,
        "citations": citations,
        "message": None if best else "No matching text found in this document.",
    }
