"""Atomic ingestion for an inclusive start date and exclusive end date in UTC."""

import argparse
import logging
import os
from datetime import UTC, date, datetime, time, timedelta
from pathlib import Path

import psycopg
import requests
from psycopg.types.json import Jsonb

from .http import Client
from .sources import electricity, weather

log = logging.getLogger(__name__)
SCHEMA = Path(__file__).resolve().parents[1] / "sql" / "raw.sql"

# Avoid overwriting a corrected file with an older copy from a concurrent backfill.
SMARD_UPSERT = """
INSERT INTO raw.smard AS s
    (series_id, region, resolution, interval_start, value, file_start_ms,
     source_version, source_created_ms)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
ON CONFLICT (series_id, region, resolution, interval_start) DO UPDATE SET
    value = excluded.value, file_start_ms = excluded.file_start_ms,
    source_version = excluded.source_version, source_created_ms = excluded.source_created_ms,
    loaded_at = transaction_timestamp()
WHERE excluded.source_created_ms >= s.source_created_ms
  AND (s.value, s.file_start_ms, s.source_version, s.source_created_ms)
      IS DISTINCT FROM (excluded.value, excluded.file_start_ms, excluded.source_version,
                        excluded.source_created_ms)
"""

# Server processing time varies even when every observation is identical.
WEATHER_UPSERT = """
INSERT INTO raw.weather AS w
    (location_id, model, observed_at, temperature_2m, wind_speed_10m, shortwave_radiation, metadata)
VALUES (%s, %s, %s, %s, %s, %s, %s)
ON CONFLICT (location_id, model, observed_at) DO UPDATE SET
    temperature_2m = excluded.temperature_2m, wind_speed_10m = excluded.wind_speed_10m,
    shortwave_radiation = excluded.shortwave_radiation, metadata = excluded.metadata,
    loaded_at = transaction_timestamp()
WHERE (w.temperature_2m, w.wind_speed_10m, w.shortwave_radiation, w.metadata - 'generationtime_ms')
      IS DISTINCT FROM (excluded.temperature_2m, excluded.wind_speed_10m,
                        excluded.shortwave_radiation, excluded.metadata - 'generationtime_ms')
"""


def ingest(dsn: str, start: date, end: date, client: Client) -> tuple[int, int]:
    if start >= end:
        raise ValueError("End date must be after start date")
    weather_rows = []
    current = datetime.combine(start, time.min, UTC)
    stop = datetime.combine(end, time.min, UTC)
    # Fetch before opening the write transaction. Keep the range bounded for backfills.
    if (end - start).days > 366:
        raise ValueError("Use windows of at most 366 days")
    power_rows = list(electricity(client, current, stop))
    while current < stop:
        next_month = (current.replace(day=28) + timedelta(days=4)).replace(day=1)
        boundary = min(stop, next_month)
        for *fields, metadata in weather(client, current, boundary):
            # Each adjacent request also returns midnight. Keep just the final overlap.
            if fields[2] == boundary and boundary < stop:
                continue
            weather_rows.append((*fields, Jsonb(metadata)))
        current = boundary

    with psycopg.connect(dsn, connect_timeout=10) as conn, conn.cursor() as cursor:
        # Serialize first-time schema creation and overlapping writers.
        cursor.execute("SELECT pg_advisory_xact_lock(hashtext('wattflow.raw'))")
        cursor.execute(SCHEMA.read_text(encoding="utf-8"))
        cursor.executemany(SMARD_UPSERT, power_rows)
        power_changes = cursor.rowcount
        cursor.executemany(WEATHER_UPSERT, weather_rows)
        weather_changes = cursor.rowcount
    log.info(
        "committed smard_rows=%d weather_rows=%d smard_changed=%d weather_changed=%d",
        len(power_rows),
        len(weather_rows),
        power_changes,
        weather_changes,
    )
    return power_changes, weather_changes


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--start", required=True, type=date.fromisoformat)
    parser.add_argument("--end", required=True, type=date.fromisoformat)
    args = parser.parse_args()
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s level=%(levelname)s %(message)s"
    )
    dsn = os.getenv("DATABASE_URL")
    if not dsn:
        parser.error("Set DATABASE_URL in the environment")
    log.info("ingest start=%s end_exclusive=%s", args.start, args.end)
    try:
        with requests.Session() as session:
            ingest(dsn, args.start, args.end, Client(session))
    except psycopg.Error as error:
        log.error(
            "database_failure type=%s sqlstate=%s", type(error).__name__, error.sqlstate
        )
        return 1
    except (
        requests.RequestException,
        ValueError,
        KeyError,
        TypeError,
        OSError,
    ) as error:
        log.error("ingest_failed type=%s detail=%s", type(error).__name__, error)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
