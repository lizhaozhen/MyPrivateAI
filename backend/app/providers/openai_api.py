"""Small OpenAI REST client using the configured API key and model names."""

from typing import Any, Dict, List

import httpx
from fastapi import HTTPException

from app.core.config import (
    EMBEDDING_BASE_URL, EMBEDDING_MODEL, EMBEDDING_PROVIDER,
    LLM_API_KEY, LLM_BASE_URL, LLM_MODEL,
)


def _request(path: str, payload: Dict[str, Any], base_url: str) -> Dict[str, Any]:
    if not LLM_API_KEY:
        raise HTTPException(status_code=503, detail="Set MYPRIVATEAI_LLM_API_KEY to enable OpenAI.")
    try:
        response = httpx.post(
            f"{base_url.rstrip('/')}/{path}",
            headers={"Authorization": f"Bearer {LLM_API_KEY}"},
            json=payload,
            timeout=120,
        )
        response.raise_for_status()
        result = response.json()
    except httpx.HTTPStatusError as error:
        status = 429 if error.response.status_code == 429 else 502
        raise HTTPException(status_code=status, detail="OpenAI request failed; check API access and model configuration.") from error
    except (httpx.HTTPError, ValueError) as error:
        raise HTTPException(status_code=502, detail="Could not connect to OpenAI or parse its response.") from error
    if not isinstance(result, dict):
        raise HTTPException(status_code=502, detail="OpenAI returned an invalid response.")
    return result


def create_embeddings(texts: List[str]) -> List[List[float]]:
    if EMBEDDING_PROVIDER != "openai":
        raise HTTPException(status_code=501, detail="Only OpenAI embeddings are currently supported.")
    result = _request(
        "embeddings", {"model": EMBEDDING_MODEL, "input": texts}, EMBEDDING_BASE_URL
    )
    items = result.get("data")
    if not isinstance(items, list) or len(items) != len(texts):
        raise HTTPException(status_code=502, detail="OpenAI returned an invalid embeddings response.")
    ordered = sorted(items, key=lambda item: item.get("index", -1))
    vectors = [item.get("embedding") for item in ordered]
    if any(not isinstance(vector, list) for vector in vectors):
        raise HTTPException(status_code=502, detail="OpenAI returned an invalid embedding vector.")
    return vectors


def generate_answer(prompt: str) -> str:
    result = _request(
        "responses",
        {"model": LLM_MODEL, "input": prompt, "max_output_tokens": 700},
        LLM_BASE_URL,
    )
    text = result.get("output_text") or _read_output_items(result.get("output", []))
    if not isinstance(text, str) or not text.strip():
        raise HTTPException(status_code=502, detail="OpenAI returned an empty answer.")
    return text.strip()


def _read_output_items(items: Any) -> str:
    texts = []
    for item in items if isinstance(items, list) else []:
        for content in item.get("content", []):
            if content.get("type") in {"output_text", "text"}:
                texts.append(content.get("text", ""))
    return "\n".join(texts)
