with expected as (
    select
        *,
        case
            when series_id = 4169 and hour_utc < timestamptz '2025-09-30 22:00:00+00'
                then 1
            else 4
        end as expected_count
    from {{ ref('stg_smard') }}
),

by_series as (
    select
        hour_utc,
        series_id,
        case
            -- Do not publish a partial sum or combine two resolutions.
            when count(*) <> expected_count
                or count(distinct interval_start) <> expected_count
                or not bool_and(
                    case when expected_count = 1
                        then resolution = 'hour' and interval_start = hour_utc
                        else resolution = 'quarterhour'
                            and mod(extract(epoch from interval_start), 900) = 0
                    end
                ) then null
            -- Rates use equal time weights. Energy readings are additive.
            when series_id = 4169 then avg(reading)
            else sum(reading)
        end as hourly_value
    from expected
    group by hour_utc, series_id, expected_count
)

select
    hour_utc,
    max(hourly_value) filter (where series_id = 4068) as solar_mwh,
    max(hourly_value) filter (where series_id = 4067) as wind_onshore_mwh,
    max(hourly_value) filter (where series_id = 1225) as wind_offshore_mwh,
    max(hourly_value) filter (where series_id = 410) as grid_load_mwh,
    max(hourly_value) filter (where series_id = 4169) as day_ahead_eur_per_mwh
from by_series
group by hour_utc
