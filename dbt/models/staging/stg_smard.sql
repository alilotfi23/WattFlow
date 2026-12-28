-- UTC truncation keeps the two autumn delivery hours distinct in every session time zone.
select
    series_id,
    interval_start,
    date_trunc('hour', interval_start, 'UTC') as hour_utc,
    resolution,
    value as reading
from {{ source('wattflow_raw', 'smard') }}
where region = 'DE'
  and series_id in (410, 1225, 4067, 4068, 4169)
