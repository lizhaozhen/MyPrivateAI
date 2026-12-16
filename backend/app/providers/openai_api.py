"""Small OpenAI REST client using the configured API key and model names."""

import logging
import re
from typing import Any, Dict, List

import httpx2

from app.core.config import (
    EMBEDDING_BASE_URL,
    EMBEDDING_MODEL,
    EMBEDDING_PROVIDER,
    LLM_API_KEY,
    LLM_BASE_URL,
    LLM_MODEL,
    LLM_PROVIDER,
)
from app.core.errors import (
    ProviderRateLimitError,
    ProviderResponseError,
    ServiceUnavailableError,
    UnsupportedProviderError,
)
from app.providers.ollama_api import create_embeddings as create_local_embeddings
from app.providers.ollama_api import generate_text as generate_local_text
from app.providers.usage import log_usage

logger = logging.getLogger("myprivateai.provider")


def _provider_error_code(response: httpx2.Response) -> str:
    try:
        payload = response.json()
        error = payload.get("error", {}) if isinstance(payload, dict) else {}
        code = error.get("code") or error.get("type") if isinstance(error, dict) else None
    except (TypeError, ValueError):
        code = None
    if not isinstance(code, str):
        return "unknown"
    return re.sub(r"[^A-Za-z0-9_.-]", "_", code[:80]) or "unknown"


def _request(path: str, payload: Dict[str, Any], base_url: str) -> Dict[str, Any]:
    if not LLM_API_KEY:
        raise ServiceUnavailableError("Set MYPRIVATEAI_LLM_API_KEY to enable OpenAI.")
    try:
        response = httpx2.post(
            f"{base_url.rstrip('/')}/{path}",
            headers={"Authorization": f"Bearer {LLM_API_KEY}"},
            json=payload,
            timeout=120,
        )
        response.raise_for_status()
        result = response.json()
    except httpx2.HTTPStatusError as error:
        logger.warning(
            "provider_request_failed",
            extra={
                "event": "provider.error",
                "provider": "openai",
                "endpoint": path,
                "status_code": error.response.status_code,
                "error_type": type(error).__name__,
                "error_code": _provider_error_code(error.response),
            },
        )
        error_class = ProviderRateLimitError if error.response.status_code == 429 else ProviderResponseError
        raise error_class("OpenAI request failed; check API access and model configuration.") from error
    except (httpx2.HTTPError, ValueError) as error:
        logger.error(
            "provider_connection_failed",
            extra={
                "event": "provider.connection_error",
                "provider": "openai",
                "endpoint": path,
                "error_type": type(error).__name__,
            },
        )
        raise ProviderResponseError("Could not connect to OpenAI or parse its response.") from error
    if not isinstance(result, dict):
        raise ProviderResponseError("OpenAI returned an invalid response.")
    log_usage("openai", path, payload, result)
    return result


def create_embeddings(texts: List[str]) -> List[List[float]]:
    if EMBEDDING_PROVIDER == "ollama":
        return create_local_embeddings(texts, EMBEDDING_BASE_URL, EMBEDDING_MODEL)
    if EMBEDDING_PROVIDER != "openai":
        raise UnsupportedProviderError("Unsupported embedding provider.")
    result = _request(
        "embeddings", {"model": EMBEDDING_MODEL, "input": texts}, EMBEDDING_BASE_URL
    )
    items = result.get("data")
    if not isinstance(items, list) or len(items) != len(texts):
        raise ProviderResponseError("OpenAI returned an invalid embeddings response.")
    ordered = sorted(items, key=lambda item: item.get("index", -1))
    vectors = [item.get("embedding") for item in ordered]
    if any(not isinstance(vector, list) for vector in vectors):
        raise ProviderResponseError("OpenAI returned an invalid embedding vector.")
    return vectors


def generate_answer(prompt: str) -> str:
    result = _generate(prompt, {}, 700)
    text = result.get("output_text") or _read_output_items(result.get("output", []))
    if not isinstance(text, str) or not text.strip():
        raise ProviderResponseError("OpenAI returned an empty answer.")
    return text.strip()


def generate_json(prompt: str) -> str:
    options = {"text": {"format": {"type": "json_object"}}}
    result = _generate(prompt, options, 2400)
    if _hit_output_limit(result):
        result = _generate(prompt, options, 8000)
    if result.get("status") == "incomplete":
        detail = (
            "The model's JSON response exceeded its output limit."
            if _hit_output_limit(result) else "The model returned an incomplete JSON response."
        )
        raise ProviderResponseError(detail)
    text = result.get("output_text") or _read_output_items(result.get("output", []))
    if not isinstance(text, str) or not text.strip():
        raise ProviderResponseError("OpenAI returned an empty JSON response.")
    return text.strip()


def _hit_output_limit(result: Dict[str, Any]) -> bool:
    details = result.get("incomplete_details")
    return (
        result.get("status") == "incomplete"
        and isinstance(details, dict)
        and details.get("reason") == "max_output_tokens"
    )


def _generate(prompt: str, options: Dict[str, Any], token_limit: int) -> Dict[str, Any]:
    if LLM_PROVIDER == "ollama":
        json_mode = bool(options.get("text"))
        return {"output_text": generate_local_text(
            prompt, LLM_BASE_URL, LLM_MODEL, token_limit, json_mode
        )}
    if LLM_PROVIDER != "openai":
        raise UnsupportedProviderError("Unsupported chat model provider.")
    payload = {
        "model": LLM_MODEL,
        "input": prompt,
        "max_output_tokens": token_limit,
        "store": False,
    }
    payload.update(options)
    return _request("responses", payload, LLM_BASE_URL)


def _read_output_items(items: Any) -> str:
    texts = []
    for item in items if isinstance(items, list) else []:
        for content in item.get("content", []):
            if content.get("type") in {"output_text", "text"}:
                texts.append(content.get("text", ""))
    return "\n".join(texts)
