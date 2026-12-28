-- Radiation is labelled by the end of its hour. Preserve that distinction until the join.
select
    location_id,
    observed_at,
    temperature_2m as temperature_c,
    wind_speed_10m as wind_speed_kmh,
    shortwave_radiation as preceding_hour_radiation_w_m2
from {{ source('wattflow_raw', 'weather') }}
where model = 'era5'
