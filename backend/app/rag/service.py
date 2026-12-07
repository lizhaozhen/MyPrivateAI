"""Build grounded answers from local retrieval results."""

from typing import Any, Dict, List

from fastapi import HTTPException

from app.providers.openai_api import generate_answer
from app.retrieval.vector_store import search_chunks


def _format_references(chunks: List[Dict[str, Any]]) -> str:
    references = []
    for index, chunk in enumerate(chunks, start=1):
        meta = chunk["metadata"]
        references.append(
            f"[{index}] {meta['filename']} (page {meta['page_number']}):\n{chunk['text']}"
        )
    return "\n\n".join(references)


def _make_prompt(question: str, chunks: List[Dict[str, Any]]) -> str:
    references = _format_references(chunks)
    return (
        "Answer the user's question using only the references below. "
        "Use the same language as the question. If the references do not support "
        "an answer, say so. Add bracket citations such as [1] to factual claims.\n\n"
        f"Question:\n{question}\n\nReferences:\n{references}"
    )


def _make_citations(chunks: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    return [
        {
            "document_id": item["metadata"]["document_id"],
            "filename": item["metadata"]["filename"],
            "page_number": item["metadata"]["page_number"],
            "excerpt": item["text"],
            "distance": item["distance"],
        }
        for item in chunks
    ]


def answer_question(customer_id: str, question: str, limit: int) -> Dict[str, Any]:
    if not question.strip():
        raise HTTPException(status_code=422, detail="Question must not be empty.")
    chunks = search_chunks(customer_id, question, limit)
    if not chunks:
        return {"answer": "No indexed document passages are available yet.", "citations": []}
    answer = generate_answer(_make_prompt(question, chunks))
    return {"answer": answer, "citations": _make_citations(chunks)}
