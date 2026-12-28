import json
import os
from contextlib import contextmanager, nullcontext
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from unittest.mock import Mock

import psycopg
import pytest
import requests

from wattflow import ingest, sources
from wattflow.http import Client

DAY = date(2024, 6, 15)
START = datetime(2024, 6, 15, tzinfo=UTC)
END = START + timedelta(days=1)
SAMPLES = Path(__file__).parents[1] / "docs" / "data-sources" / "samples"


def sample(name):
    return json.loads((SAMPLES / f"{name}.json").read_text(encoding="utf-8"))


def test_solar_week_filtered_to_day():
    client = Mock()
    client.get.side_effect = [sample("smard-index"), sample("smard-4068")]
    rows = list(sources.smard_series(client, 4068, "quarterhour", START, END))
    assert len(rows) == 96
    assert rows[0][3] == START
    assert rows[-1][3] == END - timedelta(minutes=15)


@pytest.mark.parametrize("change", ["duplicate", "gap", "null"])
def test_invalid_smard(change):
    payload = sample("smard-4068")
    rows = payload["series"]
    # Index 500 lies inside the requested UTC day of this weekly fixture.
    if change == "duplicate":
        rows.insert(500, rows[500])
    elif change == "gap":
        rows.pop(500)
    else:
        rows[500][1] = None
    client = Mock()
    client.get.side_effect = [sample("smard-index"), payload]
    with pytest.raises(ValueError):
        list(sources.smard_series(client, 4068, "quarterhour", START, END))


def test_market_change(monkeypatch):
    fetch = Mock(return_value=[])
    monkeypatch.setattr(sources, "smard_series", fetch)
    boundary = sources.PRICE_CHANGE
    start, end = boundary - sources.HOUR, boundary + sources.HOUR
    list(sources.electricity(None, start, end))
    assert fetch.call_args_list[-2].args == (None, 4169, "hour", start, boundary)
    assert fetch.call_args_list[-1].args == (None, 4169, "quarterhour", boundary, end)


def test_weather_keeps_next_midnight_and_rejects_reordered_cities():
    data = sample("open-meteo")
    client = Mock()
    client.get.return_value = data
    rows = list(sources.weather(client, START, END))
    assert len(rows) == 75
    assert rows[24][2] == END
    assert rows[13][5] == 583
    data.reverse()
    with pytest.raises(ValueError, match="grid point"):
        list(sources.weather(client, START, END))


def test_http_retry_and_permanent_failure(monkeypatch):
    sleep = Mock()
    monkeypatch.setattr("wattflow.http.time.sleep", sleep)
    session = Mock()
    limited = requests.Response()
    limited.status_code = 429
    limited.headers["Retry-After"] = "7"
    missing = requests.Response()
    missing.status_code = 404
    session.get.side_effect = [requests.Timeout(), limited, missing]
    with pytest.raises(requests.HTTPError):
        Client(session).get("https://example.org/data")
    assert session.get.call_count == 3
    sleep.assert_any_call(7)


def test_invalid_range():
    with pytest.raises(ValueError, match="after start"):
        ingest.ingest("", DAY, DAY, Mock())


def test_month_boundary_is_loaded_once(monkeypatch):
    connection = Mock()
    cursor = Mock(rowcount=0)
    connection.cursor.return_value = nullcontext(cursor)
    monkeypatch.setattr(
        ingest.psycopg, "connect", lambda *a, **kw: nullcontext(connection)
    )
    monkeypatch.setattr(ingest, "electricity", lambda *_: [])

    def example_weather(client, start, end):
        for i in range(25):
            yield ("hamburg", "era5", start + i * sources.HOUR, 10, 5, 0, {})

    monkeypatch.setattr(ingest, "weather", example_weather)
    ingest.ingest("", date(2024, 1, 31), date(2024, 2, 2), Mock())
    rows = cursor.executemany.call_args.args[1]
    assert len(rows) == len({row[2] for row in rows}) == 49


def test_postgres_replay_correction_and_rollback(monkeypatch):
    dsn = os.getenv("TEST_DATABASE_URL")
    if not dsn:
        pytest.skip("Set TEST_DATABASE_URL to an empty PostgreSQL test database")
    with psycopg.connect(dsn) as conn, conn.transaction(force_rollback=True):
        if conn.execute("SELECT to_regnamespace('raw')").fetchone()[0] is not None:
            pytest.fail("Use a test database without a raw schema")

        # Nested transactions use savepoints so a failed load can be inspected before rollback.
        @contextmanager
        def isolated_connection(*args, **kwargs):
            with conn.transaction():
                yield conn

        monkeypatch.setattr(ingest.psycopg, "connect", isolated_connection)
        client = Mock()
        data = sample("open-meteo")
        client.get.return_value = data
        power = [(4068, "DE", "quarterhour", START, 42, 1717970400000, 1, 100)]
        monkeypatch.setattr(ingest, "electricity", lambda *_: power)

        def run():
            return ingest.ingest(dsn, DAY, DAY + timedelta(days=1), client)

        assert run() == (1, 75)
        data[0]["generationtime_ms"] += 1
        assert run() == (0, 0)
        power[0] = (*power[0][:4], 43, 1717970400000, 1, 101)
        data[0]["hourly"]["temperature_2m"][0] = 50
        assert run() == (1, 1)
        assert conn.execute("SELECT count(*) FROM raw.weather").fetchone() == (75,)
        conn.execute("ALTER TABLE raw.weather ADD CHECK (temperature_2m < 60)")
        data[0]["hourly"]["temperature_2m"][0] = 70
        power[0] = (*power[0][:4], 44, 1717970400000, 1, 102)
        with pytest.raises(psycopg.errors.CheckViolation):
            run()
        assert conn.execute("SELECT value FROM raw.smard").fetchall() == [(43,)]
