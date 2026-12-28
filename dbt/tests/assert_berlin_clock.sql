-- Reconstruct each UTC instant from local time and offset. A repeated 02:00
-- must map to two different instants, while the spring gap has no 02:00.
with hours as (
    select *,
           lag(hour_utc) over (order by hour_utc) as previous_utc,
           lag(berlin_time) over (order by hour_utc) as previous_local
    from {{ ref('dim_hour') }}
)
select hour_utc
from hours
where berlin_time is distinct from hour_utc at time zone 'Europe/Berlin'
   or berlin_date is distinct from berlin_time::date
   or (berlin_time - make_interval(hours => utc_offset_hours)) at time zone 'UTC'
        is distinct from hour_utc
   or (hour_utc - previous_utc = interval '1 hour'
       and berlin_time - previous_local not in (interval '0', interval '1 hour', interval '2 hours'))
