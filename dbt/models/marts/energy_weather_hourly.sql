-- Collapse the city grain before joining national totals to avoid triple counting.
with weather as (
    select
        hour_utc,
        case when count(temperature_c) = 3 then avg(temperature_c) end as mean_temperature_c,
        case when count(wind_speed_kmh) = 3 then avg(wind_speed_kmh) end as mean_wind_speed_kmh,
        case when count(radiation_w_m2) = 3 then avg(radiation_w_m2) end as mean_radiation_w_m2
    from {{ ref('fct_weather_hourly') }}
    group by hour_utc
)

select
    h.hour_utc,
    h.berlin_time,
    h.berlin_date,
    h.utc_offset_hours,
    e.solar_mwh,
    e.wind_onshore_mwh,
    e.wind_offshore_mwh,
    e.solar_mwh + e.wind_onshore_mwh + e.wind_offshore_mwh as wind_and_solar_mwh,
    e.grid_load_mwh,
    e.day_ahead_eur_per_mwh,
    w.mean_temperature_c,
    w.mean_wind_speed_kmh,
    w.mean_radiation_w_m2
from {{ ref('dim_hour') }} as h
join {{ ref('fct_electricity_hourly') }} as e using (hour_utc)
join weather as w using (hour_utc)
