-- Compare the reporting table to the source grain to catch lost hours and
-- accidental multiplication of national production by the number of cities.
with power as (
    select hour_utc,
           sum(reading) filter (where series_id in (4068, 4067, 1225)) as generation,
           sum(reading) filter (where series_id = 410) as demand,
           avg(reading) filter (where series_id = 4169) as price
    from {{ ref('stg_smard') }}
    group by hour_utc
)
select hour_utc
from power full join {{ ref('energy_weather_hourly') }} as report using (hour_utc)
where power.generation is distinct from report.wind_and_solar_mwh
   or power.demand is distinct from report.grid_load_mwh
   or power.price is distinct from report.day_ahead_eur_per_mwh
