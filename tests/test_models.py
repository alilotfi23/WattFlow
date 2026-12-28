"""Read-only checks for the reference windows documented in the dbt guide."""

import os
from decimal import Decimal

import psycopg
import pytest


@pytest.fixture(scope="module")
def db():
    url = os.getenv("MODEL_TEST_DATABASE_URL")
    if not url:
        pytest.skip("Set MODEL_TEST_DATABASE_URL to a built reference database")
    with psycopg.connect(url) as conn:
        conn.read_only = True
        conn.execute("SET search_path TO analytics")
        yield conn


def test_reference_hour(db):
    result = db.execute("""
        select solar_mwh, wind_onshore_mwh, wind_offshore_mwh, grid_load_mwh,
               day_ahead_eur_per_mwh, mean_temperature_c, mean_wind_speed_kmh,
               mean_radiation_w_m2
        from energy_weather_hourly
        where hour_utc = timestamptz '2024-06-15 12:00+00'
    """).fetchall()
    assert len(result) == 1
    assert tuple(map(float, result[0])) == pytest.approx(
        (31521.25, 12282.25, 1761.25, 46043.5, -80.01, 53.2 / 3, 60.1 / 3, 501)
    )


def test_local_clock_change(db):
    # Both occurrences of 02:00 exist, in offset order +02 then +01.
    result = db.execute("""
        select count(*), count(distinct hour_utc), count(distinct berlin_time),
               array_agg(utc_offset_hours order by hour_utc)
                   filter (where extract(hour from berlin_time) = 2)
        from energy_weather_hourly
        where berlin_date = date '2024-10-27'
    """).fetchone()
    assert result == (25, 25, 24, [2, 1])


def test_quarter_hour_price(db):
    # The first four rates after the change have equal duration, so each has weight 1/4.
    result = db.execute("""
        select day_ahead_eur_per_mwh
        from energy_weather_hourly
        where hour_utc = timestamptz '2025-09-30 22:00+00'
    """).fetchall()
    assert result == [(Decimal("91.565"),)]
