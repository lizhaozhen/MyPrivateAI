"""Log token counts for each model call, without prompts or outputs."""

import logging
from typing import Any, Dict

logger = logging.getLogger("myprivateai.provider")

# Where each provider reports the tokens it read and wrote.
USAGE_FIELDS = {
    "openai": ("input_tokens", "output_tokens"),
    "ollama": ("prompt_eval_count", "eval_count"),
}


def log_usage(provider: str, endpoint: str, payload: Dict[str, Any], result: Dict[str, Any]) -> None:
    source = result.get("usage") if provider == "openai" else result
    if not isinstance(source, dict):
        return
    read_key, write_key = USAGE_FIELDS[provider]
    input_tokens, output_tokens = source.get(read_key), source.get(write_key)
    if not isinstance(input_tokens, int) and not isinstance(output_tokens, int):
        return
    logger.info("provider_usage", extra={
        "event": "provider.usage", "provider": provider, "endpoint": endpoint,
        "model": payload.get("model"),
        "input_tokens": input_tokens if isinstance(input_tokens, int) else None,
        "output_tokens": output_tokens if isinstance(output_tokens, int) else None,
    })
