import json
import logging
from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from app.core.logging_config import JsonFormatter, log_timezone


def _timestamp(formatter: JsonFormatter, utc_time: str) -> str:
    record = logging.LogRecord("test", logging.INFO, __file__, 1, "Sample", (), None)
    record.created = datetime.fromisoformat(utc_time).timestamp()
    return json.loads(formatter.format(record))["timestamp"]


def test_log_timestamp_defaults_to_utc(monkeypatch):
    monkeypatch.delenv("MYPRIVATEAI_LOG_TIMEZONE", raising=False)

    assert _timestamp(JsonFormatter(), "2026-07-01T20:30:00+00:00") == "2026-07-01T20:30:00+00:00"


@pytest.mark.parametrize(("utc_time", "expected"), [
    ("2026-07-01T20:30:00+00:00", "2026-07-02T06:30:00+10:00"),
    ("2026-12-04T20:30:00+00:00", "2026-12-05T07:30:00+11:00"),
])
def test_log_timestamp_uses_configured_zone_with_daylight_saving(monkeypatch, utc_time, expected):
    monkeypatch.setenv("MYPRIVATEAI_LOG_TIMEZONE", "Australia/Sydney")

    assert _timestamp(JsonFormatter(), utc_time) == expected


@pytest.mark.parametrize("value", ["Not/AZone", "../etc", "   "])
def test_unknown_or_blank_zone_falls_back_to_utc(monkeypatch, value):
    monkeypatch.setenv("MYPRIVATEAI_LOG_TIMEZONE", value)

    assert log_timezone() == ZoneInfo("UTC")


def test_assistant_tool_calls_log_the_tool_and_outcome():
    record = logging.LogRecord("test", logging.INFO, __file__, 1, "assistant_tool_called", (), None)
    record.event, record.tool, record.outcome, record.prompt = "assistant.tool", "list_manual_expenses", "ok", "private"
    logged = json.loads(JsonFormatter().format(record))
    assert logged["tool"] == "list_manual_expenses" and logged["outcome"] == "ok" and "prompt" not in logged
