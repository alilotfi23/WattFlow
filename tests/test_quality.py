"""Offline fault injection for the same source readers used by the CLI."""

import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
from unittest.mock import Mock
from zoneinfo import ZoneInfo

import pytest

from wattflow.sources import smard_series, weather

SAMPLE = Path(__file__).parents[1] / "docs/data-sources/samples/open-meteo.json"
BERLIN = ZoneInfo("Europe/Berlin")


@pytest.mark.parametrize(
    "fault", ["null", "duplicate", "gap", "nonfinite", "wrong_offset"]
)
def test_bad_weather_fails_before_loading(fault):
    records = json.loads(SAMPLE.read_text(encoding="utf-8"))
    columns = records[0]["hourly"]
    # Preserve the array length when corrupting timestamps: a row count alone cannot detect this.
    if fault == "null":
        columns["shortwave_radiation"][24] = None
    elif fault == "duplicate":
        columns["time"][11] = columns["time"][10]
    elif fault == "gap":
        columns["time"].pop(9)
    elif fault == "nonfinite":
        columns["temperature_2m"][0] = float("nan")
    else:
        records[0]["utc_offset_seconds"] = 3600

    client = Mock()
    client.get.return_value = records
    start = datetime(2024, 6, 15, tzinfo=UTC)
    with pytest.raises(ValueError):
        list(weather(client, start, start + timedelta(days=1)))


@pytest.mark.parametrize(("month", "day", "count"), [(3, 31, 92), (10, 27, 100)])
def test_dst_days_preserve_each_utc_interval(month, day, count):
    # Derive the two local midnights independently before switching to elapsed UTC time.
    midnight = datetime(2024, month, day, tzinfo=BERLIN)
    start = midnight.astimezone(UTC)
    end = (midnight + timedelta(days=1)).astimezone(UTC)
    epoch_ms = int(start.timestamp() * 1000)
    pairs = [[epoch_ms + i * 900_000, 1] for i in range(count)]
    payload = {"series": pairs, "meta_data": {"created": epoch_ms, "version": 1}}

    def read():
        client = Mock()
        client.get.side_effect = [{"timestamps": [epoch_ms]}, payload]
        return list(smard_series(client, 4068, "quarterhour", start, end))

    rows = read()
    assert len({row[3] for row in rows}) == count
    local = [row[3].astimezone(BERLIN) for row in rows]
    assert sum(t.hour == 2 for t in local) == (0 if month == 3 else 8)

    # Forcing a 24-hour local day would invent a spring observation or lose an autumn one.
    if month == 3:
        pairs.insert(8, pairs[7])
    else:
        del pairs[12:16]
    with pytest.raises(ValueError, match="expected"):
        read()
