"""Central standard-library logging setup with pluggable handlers."""

import json
import logging
import os
import sys
from datetime import datetime
from typing import Any, Dict
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

DEFAULT_LOG_TIMEZONE = "UTC"


def log_timezone() -> ZoneInfo:
    """Read the IANA zone for log timestamps; fall back to UTC when unset or unknown."""
    name = os.getenv("MYPRIVATEAI_LOG_TIMEZONE", "").strip() or DEFAULT_LOG_TIMEZONE
    try:
        return ZoneInfo(name)
    except (ZoneInfoNotFoundError, ValueError):
        return ZoneInfo(DEFAULT_LOG_TIMEZONE)


class JsonFormatter(logging.Formatter):
    """Format selected, privacy-safe fields as one JSON object per line."""

    fields = (
        "event", "method", "path", "status_code", "duration_ms",
        "size_bytes", "page_count", "page_number", "chunk_count", "error_type",
        "error_location", "provider", "endpoint", "error_code", "rate_limit_group",
        "schema_version", "migration", "model", "input_tokens", "output_tokens", "tool", "outcome",
    )

    def __init__(self, timezone: ZoneInfo | None = None) -> None:
        super().__init__()
        self.timezone = timezone or log_timezone()

    def format(self, record: logging.LogRecord) -> str:
        payload: Dict[str, Any] = {
            "timestamp": datetime.fromtimestamp(record.created, self.timezone).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        for field in self.fields:
            if hasattr(record, field):
                payload[field] = getattr(record, field)
        return json.dumps(payload, ensure_ascii=False, separators=(",", ":"))


def configure_logging() -> None:
    """Configure stdout as the default sink; future handlers belong here."""
    level_name = os.getenv("MYPRIVATEAI_LOG_LEVEL", "INFO").upper()
    level = getattr(logging, level_name, logging.INFO)
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())

    root = logging.getLogger()
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(level)

    access_logger = logging.getLogger("uvicorn.access")
    access_logger.handlers.clear()
    access_logger.disabled = True
    server_logger = logging.getLogger("uvicorn.error")
    server_logger.handlers.clear()
    server_logger.propagate = True
