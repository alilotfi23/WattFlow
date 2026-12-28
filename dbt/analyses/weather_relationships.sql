-- Pearson correlations use pairwise non-null observations. Check coverage before comparing periods.
select
    count(*) as hours,
    count(*) filter (where day_ahead_eur_per_mwh < 0) as negative_price_hours,
    corr(mean_radiation_w_m2, solar_mwh) as sunlight_vs_solar,
    corr(mean_wind_speed_kmh, wind_onshore_mwh) as wind_vs_onshore,
    corr(mean_temperature_c, grid_load_mwh) as temperature_vs_load,
    corr(wind_and_solar_mwh, day_ahead_eur_per_mwh) as generation_vs_price
from {{ ref('energy_weather_hourly') }}
