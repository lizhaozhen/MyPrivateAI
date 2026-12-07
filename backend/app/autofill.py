"""Ground job application field suggestions in the user's indexed documents."""

import json
from typing import Any, Dict, List

from fastapi import HTTPException

from app.documents.retrieval_schemas import AutofillField, AutofillSuggestion
from app.providers.openai_api import generate_json
from app.retrieval.vector_store import search_chunks


def _search_query(fields: List[AutofillField]) -> str:
    descriptions = [
        " ".join((field.label, field.field_type, field.placeholder, field.autocomplete))
        for field in fields
    ]
    return "Job application profile information: " + " | ".join(descriptions)


def _format_chunks(chunks: List[Dict[str, Any]]) -> str:
    return "\n\n".join(
        f"[{index}] {chunk['metadata']['filename']} page "
        f"{chunk['metadata']['page_number']}:\n{chunk['text']}"
        for index, chunk in enumerate(chunks, start=1)
    )


def _make_prompt(fields: List[AutofillField], chunks: List[Dict[str, Any]]) -> str:
    field_data = [field.model_dump() for field in fields]
    return (
        "Suggest values for blank job application fields using only the profile "
        "references. Never invent or infer personal facts. Omit unknown fields. "
        "For select fields, value must exactly match one provided option. "
        "Return only JSON: {\"suggestions\":[{\"field_id\":\"...\","
        "\"value\":\"...\",\"source_refs\":[1]}]}.\n\n"
        f"Fields:\n{json.dumps(field_data, ensure_ascii=False)}\n\n"
        f"References:\n{_format_chunks(chunks)}"
    )


def _parse_suggestions(answer: str, valid_ids: set[str]) -> List[AutofillSuggestion]:
    try:
        payload = json.loads(answer)
    except (TypeError, ValueError) as error:
        raise HTTPException(status_code=502, detail="Model returned invalid autofill JSON.") from error
    items = payload.get("suggestions") if isinstance(payload, dict) else None
    if not isinstance(items, list):
        raise HTTPException(status_code=502, detail="Model returned no autofill suggestions list.")
    suggestions = []
    for item in items:
        field_id = item.get("field_id") if isinstance(item, dict) else None
        if not isinstance(field_id, str) or field_id not in valid_ids:
            continue
        value = item.get("value")
        if not isinstance(value, str) or not value.strip():
            continue
        refs = item.get("source_refs", [])
        suggestions.append(AutofillSuggestion(
            field_id=field_id, value=value.strip()[:2000],
            source_refs=[ref for ref in refs if isinstance(ref, int) and ref > 0][:8]
            if isinstance(refs, list) else [],
        ))
    return suggestions


def suggest_values(customer_id: str, fields: List[AutofillField]) -> Dict[str, Any]:
    chunks = search_chunks(customer_id, _search_query(fields), 8)
    if not chunks:
        return {"suggestions": [], "citations": [], "message": "No indexed profile documents found."}
    suggestions = _parse_suggestions(
        generate_json(_make_prompt(fields, chunks)), {field.id for field in fields}
    )
    citations = [
        {"document_id": chunk["metadata"]["document_id"],
         "filename": chunk["metadata"]["filename"],
         "page_number": chunk["metadata"]["page_number"],
         "excerpt": chunk["text"], "distance": chunk["distance"]}
        for chunk in chunks
    ]
    return {"suggestions": suggestions, "citations": citations, "message": ""}
