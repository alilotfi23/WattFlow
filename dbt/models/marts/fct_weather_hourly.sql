-- An exact timestamp match prevents an observation after a gap from shifting backwards.
select
    h.hour_utc,
    l.location_id,
    w.temperature_c,
    w.wind_speed_kmh,
    closing.preceding_hour_radiation_w_m2 as radiation_w_m2
from {{ ref('dim_hour') }} as h
-- Build all expected pairs so missing cities remain visible to the not-null tests.
cross join {{ ref('dim_location') }} as l
left join {{ ref('stg_weather') }} as w
    on w.location_id = l.location_id and w.observed_at = h.hour_utc
left join {{ ref('stg_weather') }} as closing
    on closing.location_id = l.location_id
    and closing.observed_at = h.hour_utc + interval '1 hour'
