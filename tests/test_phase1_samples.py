"""Offline checks for the published exploration samples, using Python 3.11+."""

import json
import unittest
from datetime import UTC, datetime, timedelta
from math import isfinite
from pathlib import Path

SAMPLES = Path(__file__).resolve().parents[1] / "docs" / "data-sources" / "samples"
NOON = datetime(2024, 6, 15, 12, tzinfo=UTC)
NOON_MS = int(NOON.timestamp() * 1000)


def sample(name: str) -> dict | list:
    return json.loads((SAMPLES / f"{name}.json").read_text(encoding="utf-8"))


class TestPhaseOne(unittest.TestCase):
    def test_smard_time_and_values(self) -> None:
        # Only the solar fixture contains a whole week. The other files cover one hour.
        previous, start, end = sample("smard-index")["timestamps"]
        self.assertLess(previous, start)
        self.assertLessEqual(start, NOON_MS)
        self.assertLess(NOON_MS, end)
        for series_id in (4068, 4067, 1225, 410, 4169):
            with self.subTest(series_id=series_id):
                response = sample(f"smard-{series_id}")
                self.assertEqual(response["meta_data"]["version"], 1)
                self.assertIsInstance(response["meta_data"]["created"], int)
                rows = response["series"]
                first, stop = (start, end) if series_id == 4068 else (NOON_MS, NOON_MS + 3_600_000)
                step = 3_600_000 if series_id == 4169 else 900_000
                self.assertEqual([t for t, _ in rows], list(range(first, stop, step)))
                for _, value in rows:
                    self.assertIn(type(value), (float, int))
                    self.assertTrue(isfinite(value))

    def test_electricity_example(self) -> None:
        solar = dict(sample("smard-4068")["series"])
        total = sum(solar[NOON_MS + i * 900_000] for i in range(4))
        self.assertEqual(total, 31_521.25)
        self.assertEqual(sample("smard-4169")["series"], [[NOON_MS, -80.01]])

    def test_weather_example(self) -> None:
        expected = [
            (53.5, 10.0, 16.3, 23.2, 583),
            (52.5, 13.5, 19.6, 21.1, 599),
            (48.25, 11.5, 17.3, 15.8, 321),
        ]
        units = {
            "time": "iso8601",
            "temperature_2m": "°C",
            "wind_speed_10m": "km/h",
            "shortwave_radiation": "W/m²",
        }
        hours = [(NOON + timedelta(hours=i)).strftime("%Y-%m-%dT%H:%M") for i in range(-12, 36)]
        for city, values in zip(sample("open-meteo"), expected, strict=True):
            with self.subTest(latitude=city["latitude"]):
                self.assertEqual(city["timezone"], "GMT")
                self.assertEqual(city["utc_offset_seconds"], 0)
                self.assertEqual(city["hourly_units"], units)
                hourly = city["hourly"]
                self.assertEqual(hourly["time"], hours)
                for field in units.keys() - {"time"}:
                    self.assertEqual(len(hourly[field]), len(hours))
                    self.assertTrue(all(type(v) in (float, int) and isfinite(v) for v in hourly[field]))
                observed = (
                    city["latitude"], city["longitude"],
                    hourly["temperature_2m"][12], hourly["wind_speed_10m"][12],
                    hourly["shortwave_radiation"][13],  # Mean over 12:00–13:00 UTC.
                )
                self.assertEqual(observed, values)
