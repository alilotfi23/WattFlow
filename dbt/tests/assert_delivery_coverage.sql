-- Ingestion operates on whole UTC days. Separate backfill windows may be months apart.
-- An explicit range also exposes a missing day with no surviving source rows.
{% set start = var('quality_start', none) %}
{% set stop = var('quality_end', none) %}
{% if start is not none or stop is not none %}
    {% if not start or not stop %}
        {{ exceptions.raise_compiler_error("Set both quality_start and quality_end") }}
    {% endif %}
    {% set first = modules.datetime.datetime.strptime(start, '%Y-%m-%d') %}
    {% set last = modules.datetime.datetime.strptime(stop, '%Y-%m-%d') %}
    {% if first >= last %}
        {{ exceptions.raise_compiler_error("quality_end must be after quality_start") }}
    {% endif %}
{% endif %}

with days as (
    select distinct (interval_start at time zone 'UTC')::date as utc_day
    from {{ source('wattflow_raw', 'smard') }}
    union
    -- A closing midnight alone is not evidence that the next day was requested.
    select distinct (observed_at at time zone 'UTC')::date
    from {{ source('wattflow_raw', 'weather') }}
    where (observed_at at time zone 'UTC')::time <> time '00:00'
    {% if start is not none %}
    union
    select date '{{ first.date() }}' + i
    from generate_series(0, date '{{ last.date() }}' - date '{{ first.date() }}' - 1) as g(i)
    {% endif %}
),
expected as (
    select (utc_day + make_interval(hours => n)) at time zone 'UTC' as hour_utc
    from days cross join generate_series(0, 23) as hours(n)
),
actual as (
    select date_trunc('hour', interval_start, 'UTC') as hour_utc,
           count(distinct series_id) as series_count,
           count(*) as readings,
           count(distinct (series_id, interval_start)) as distinct_readings
    from {{ source('wattflow_raw', 'smard') }}
    group by 1
)
select hour_utc
from expected left join actual using (hour_utc)
where series_count is distinct from 5
   or readings <> distinct_readings
   or readings <> case when hour_utc < timestamptz '2025-09-30 22:00+00' then 17 else 20 end
union all
-- A completely empty load must not pass by vacuous truth.
select null::timestamptz where not exists (select 1 from days)
