import json
import logging
from datetime import datetime

import pytest

from app.core.logging_config import JsonFormatter


@pytest.mark.parametrize(("utc_time", "expected"), [
    ("2026-07-01T20:30:00+00:00", "2026-07-02T06:30:00+10:00"),
    ("2026-12-04T20:30:00+00:00", "2026-12-05T07:30:00+11:00"),
])
def test_log_timestamp_uses_hobart_local_time(utc_time, expected):
    record = logging.LogRecord("test", logging.INFO, __file__, 1, "Sample", (), None)
    record.created = datetime.fromisoformat(utc_time).timestamp()

    assert json.loads(JsonFormatter().format(record))["timestamp"] == expected
