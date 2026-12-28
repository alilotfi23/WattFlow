"""Normalize source envelopes while retaining the original observation times."""

from bisect import bisect_right
from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from math import isfinite

from .http import Client

SMARD = "https://www.smard.de/app/chart_data"
ARCHIVE = "https://archive-api.open-meteo.com/v1/archive"
# Midnight in Berlin on 1 October 2025 was still on summer time (UTC+2).
PRICE_CHANGE = datetime(2025, 9, 30, 22, tzinfo=UTC)
CITIES = {"hamburg": (53.55, 9.99), "berlin": (52.52, 13.41), "munich": (48.14, 11.58)}
UNITS = {
    "time": "iso8601",
    "temperature_2m": "°C",
    "wind_speed_10m": "km/h",
    "shortwave_radiation": "W/m²",
}
HOUR = timedelta(hours=1)


def number(value: object, field: str) -> float | int:
    # JSON booleans behave like integers in Python but are never measurements.
    if type(value) not in (int, float) or not isfinite(value):
        raise ValueError(f"Missing or invalid number: {field}")
    return value


def integer(value: object, field: str) -> int:
    if type(value) is not int:
        raise ValueError(f"Invalid integer: {field}")
    return value


def smard_series(
    client: Client, series: int, resolution: str, start: datetime, end: datetime
) -> Iterator[tuple]:
    base = f"{SMARD}/{series}/DE"
    starts = client.get(f"{base}/index_{resolution}.json")["timestamps"]
    if (
        not starts
        or any(type(t) is not int for t in starts)
        or starts != sorted(set(starts))
    ):
        raise ValueError(f"Invalid SMARD index: {series}")
    window_start = int(start.timestamp() * 1000)
    expected = window_start
    stop = int(end.timestamp() * 1000)
    step = 900_000 if resolution == "quarterhour" else 3_600_000
    # The first delivery may lie inside a file. DST makes fixed week lengths unsafe.
    first = bisect_right(starts, expected) - 1
    if first < 0:
        raise ValueError(f"Missing SMARD coverage: {series}")
    for file_start in starts[first:]:
        if file_start >= stop:
            break
        data = client.get(f"{base}/{series}_DE_{resolution}_{file_start}.json")
        meta = data["meta_data"]
        version = integer(meta["version"], "version")
        created = integer(meta["created"], "created")
        for timestamp, value in data["series"]:
            integer(timestamp, "timestamp")
            if timestamp < window_start or timestamp >= stop:
                continue
            # An exact UTC sequence catches gaps, duplicates and reordered readings.
            if timestamp != expected:
                raise ValueError(
                    f"SMARD {series}: expected {expected}, received {timestamp}"
                )
            yield (
                series,
                "DE",
                resolution,
                datetime.fromtimestamp(timestamp / 1000, UTC),
                number(value, f"SMARD {series} at {timestamp}"),
                file_start,
                version,
                created,
            )
            expected += step
    if expected != stop:
        raise ValueError(f"Incomplete SMARD series {series} at {expected}")


def electricity(client: Client, start: datetime, end: datetime) -> Iterator[tuple]:
    for series in (410, 1225, 4067, 4068):
        yield from smard_series(client, series, "quarterhour", start, end)
    if start < PRICE_CHANGE:
        yield from smard_series(client, 4169, "hour", start, min(end, PRICE_CHANGE))
    if end > PRICE_CHANGE:
        yield from smard_series(
            client, 4169, "quarterhour", max(start, PRICE_CHANGE), end
        )


def weather(client: Client, start: datetime, end: datetime) -> Iterator[tuple]:
    # The final midnight carries radiation for the last requested hour.
    response = client.get(
        ARCHIVE,
        latitude=",".join(str(lat) for lat, _ in CITIES.values()),
        longitude=",".join(str(lon) for _, lon in CITIES.values()),
        start_date=start.date().isoformat(),
        end_date=end.date().isoformat(),
        hourly="temperature_2m,wind_speed_10m,shortwave_radiation",
        models="era5",
        timezone="GMT",
        timeformat="iso8601",
        wind_speed_unit="kmh",
        temperature_unit="celsius",
    )
    if not isinstance(response, list) or len(response) != len(CITIES):
        raise ValueError("Unexpected Open-Meteo location count")
    hours = (end - start) // HOUR
    for (city, (lat, lon)), record in zip(CITIES.items(), response, strict=True):
        # Allow ERA5 grid rounding while rejecting responses assigned to the wrong city.
        if (
            abs(number(record["latitude"], "latitude") - lat) > 0.26
            or abs(number(record["longitude"], "longitude") - lon) > 0.26
        ):
            raise ValueError(f"Unexpected grid point for {city}")
        if record["utc_offset_seconds"] != 0 or record["timezone"] not in (
            "GMT",
            "UTC",
        ):
            raise ValueError(f"Expected UTC for {city}")
        if record["hourly_units"] != UNITS:
            raise ValueError(f"Unexpected units for {city}")
        columns = record["hourly"]
        if any(len(columns[key]) != hours + 24 for key in UNITS):
            raise ValueError(f"Incomplete weather response for {city}")
        metadata = {k: v for k, v in record.items() if k != "hourly"}
        metadata.update(requested_latitude=lat, requested_longitude=lon)
        for i in range(hours + 1):
            instant = start + i * HOUR
            if columns["time"][i] != instant.strftime("%Y-%m-%dT%H:%M"):
                raise ValueError(
                    f"Unexpected weather timestamp for {city} at {instant}"
                )
            values = [
                number(columns[key][i], f"{city} {key} at {instant}")
                for key in ("temperature_2m", "wind_speed_10m", "shortwave_radiation")
            ]
            yield (city, "era5", instant, *values, metadata)
