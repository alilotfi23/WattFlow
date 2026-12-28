-- PostgreSQL numeric columns can store non-finite values. Negative prices and
-- sub-zero temperatures are valid, but speed and irradiance cannot be negative.
select interval_start as reading_time, 'smard' as provider
from {{ source('wattflow_raw', 'smard') }}
where value::text in ('NaN', 'Infinity', '-Infinity')
   or (series_id <> 4169 and value < 0)
   or mod(extract(epoch from interval_start), 900) <> 0
   or resolution <> case
       when series_id = 4169 and interval_start < timestamptz '2025-09-30 22:00+00'
           then 'hour' else 'quarterhour' end
   or (resolution = 'hour' and mod(extract(epoch from interval_start), 3600) <> 0)
union all
select observed_at, 'weather'
from {{ source('wattflow_raw', 'weather') }}
where mod(extract(epoch from observed_at), 3600) <> 0
   or wind_speed_10m < 0 or shortwave_radiation < 0
   or temperature_2m::text in ('NaN', 'Infinity', '-Infinity')
   or wind_speed_10m::text in ('NaN', 'Infinity', '-Infinity')
   or shortwave_radiation::text in ('NaN', 'Infinity', '-Infinity')
