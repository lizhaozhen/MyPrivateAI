"""Client for local Ollama chat and embedding endpoints."""

import logging
from typing import Any, Dict, List

import httpx2

from app.core.errors import ProviderResponseError, ServiceUnavailableError
from app.providers.usage import log_usage

logger = logging.getLogger("myprivateai.provider")


def _post(base_url: str, endpoint: str, payload: Dict[str, Any]) -> Dict[str, Any]:
    try:
        response = httpx2.post(
            f"{base_url.rstrip('/')}/api/{endpoint}", json=payload, timeout=300
        )
        response.raise_for_status()
        result = response.json()
    except httpx2.HTTPStatusError as error:
        logger.warning("ollama_request_failed", extra={
            "event": "provider.error", "provider": "ollama",
            "endpoint": endpoint, "status_code": error.response.status_code,
        })
        raise ServiceUnavailableError("Ollama could not serve the request. Check that it is running and the model is installed.",
        ) from error
    except (httpx2.HTTPError, ValueError) as error:
        logger.warning("ollama_connection_failed", extra={
            "event": "provider.connection_error", "provider": "ollama",
            "endpoint": endpoint, "error_type": type(error).__name__,
        })
        raise ServiceUnavailableError("Cannot connect to the local Ollama server."
        ) from error
    if not isinstance(result, dict):
        raise ProviderResponseError("Ollama returned an invalid response.")
    log_usage("ollama", endpoint, payload, result)
    return result


def create_embeddings(texts: List[str], base_url: str, model: str) -> List[List[float]]:
    result = _post(base_url, "embed", {"model": model, "input": texts})
    vectors = result.get("embeddings")
    if not isinstance(vectors, list) or len(vectors) != len(texts):
        raise ProviderResponseError("Ollama returned invalid embeddings.")
    if any(not isinstance(vector, list) for vector in vectors):
        raise ProviderResponseError("Ollama returned invalid embeddings.")
    return vectors


def generate_text(
    prompt: str, base_url: str, model: str, token_limit: int, json_mode: bool
) -> str:
    payload = _chat_payload(prompt, model, token_limit, json_mode)
    result = _post(base_url, "chat", payload)
    message = result.get("message")
    text = message.get("content") if isinstance(message, dict) else None
    if not isinstance(text, str) or not text.strip():
        raise ProviderResponseError("Ollama returned an empty answer.")
    return text.strip()


def _chat_payload(prompt: str, model: str, token_limit: int, json_mode: bool) -> Dict[str, Any]:
    payload: Dict[str, Any] = {
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "stream": False,
        "think": False,
        "options": {"num_predict": token_limit},
    }
    if json_mode:
        payload["format"] = "json"
    return payload
