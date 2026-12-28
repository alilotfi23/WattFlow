-- Three distinct city rows per hour are required, even if an entire city disappears.
select h.hour_utc
from {{ ref('dim_hour') }} as h
left join {{ ref('fct_weather_hourly') }} as w using (hour_utc)
group by h.hour_utc
having count(w.location_id) <> 3 or count(distinct w.location_id) <> 3
