-- Use the dashboard's fixed UTC week, even when daily loads have added more rows.
-- Pearson correlations are descriptive. A missing input would reduce the pair count.
select
    count(*) as delivery_hours,
    round(sum(wind_and_solar_mwh) / 1000, 2) as wind_and_solar_gwh,
    round(avg(day_ahead_eur_per_mwh), 2) as mean_price_eur_per_mwh,
    count(*) filter (where day_ahead_eur_per_mwh < 0) as negative_price_hours,
    round(corr(mean_radiation_w_m2, solar_mwh)::numeric, 3) as sunlight_vs_solar,
    round(corr(mean_wind_speed_kmh, wind_onshore_mwh)::numeric, 3) as wind_vs_onshore,
    round(corr(mean_temperature_c, grid_load_mwh)::numeric, 3) as temperature_vs_load,
    round(corr(mean_radiation_w_m2, day_ahead_eur_per_mwh)::numeric, 3) as sunlight_vs_price,
    round(corr(mean_wind_speed_kmh, day_ahead_eur_per_mwh)::numeric, 3) as wind_vs_price,
    round(corr(mean_temperature_c, day_ahead_eur_per_mwh)::numeric, 3) as temperature_vs_price,
    round(corr(wind_and_solar_mwh, day_ahead_eur_per_mwh)::numeric, 3) as generation_vs_price
from analytics.energy_weather_hourly
where hour_utc >= timestamptz '2024-06-10 00:00+00'
  and hour_utc < timestamptz '2024-06-17 00:00+00';
