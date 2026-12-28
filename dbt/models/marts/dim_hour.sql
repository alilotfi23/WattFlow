-- Only SMARD defines delivery hours. The weather feed includes one extra closing midnight.
with hours as (
    select distinct hour_utc
    from {{ ref('stg_smard') }}
)

select
    hour_utc,
    hour_utc at time zone 'Europe/Berlin' as berlin_time,
    (hour_utc at time zone 'Europe/Berlin')::date as berlin_date,
    extract(epoch from (
        (hour_utc at time zone 'Europe/Berlin') - (hour_utc at time zone 'UTC')
    ))::integer / 3600 as utc_offset_hours
from hours
