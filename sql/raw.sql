CREATE SCHEMA IF NOT EXISTS raw;

CREATE TABLE IF NOT EXISTS raw.smard (
    series_id integer NOT NULL,
    region text NOT NULL,
    resolution text NOT NULL CHECK (resolution IN ('quarterhour', 'hour')),
    interval_start timestamptz NOT NULL,
    value numeric NOT NULL,
    file_start_ms bigint NOT NULL,
    source_version integer NOT NULL,
    source_created_ms bigint NOT NULL,
    loaded_at timestamptz NOT NULL DEFAULT transaction_timestamp(),
    PRIMARY KEY (series_id, region, resolution, interval_start)
);

CREATE TABLE IF NOT EXISTS raw.weather (
    location_id text NOT NULL,
    model text NOT NULL,
    observed_at timestamptz NOT NULL,
    temperature_2m numeric NOT NULL,
    wind_speed_10m numeric NOT NULL,
    shortwave_radiation numeric NOT NULL,
    metadata jsonb NOT NULL,
    loaded_at timestamptz NOT NULL DEFAULT transaction_timestamp(),
    PRIMARY KEY (location_id, model, observed_at)
);
