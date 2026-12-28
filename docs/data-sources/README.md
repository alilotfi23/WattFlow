**English** · [Deutsch](README.de.md) · [WattFlow](../../README.md)

# Data sources and field guide

## Analysis window

Use the half-open UTC interval from `2024-01-01T00:00Z` up to but excluding `2025-01-01T00:00Z`. The start belongs to the interval and the end belongs to the next one. This leap year includes four seasons and both clock changes. Expected coverage is 8,784 hours, 35,136 quarter-hours per energy series, 8,784 prices and 26,352 location-hours of weather. These are target counts for the full year. The files below contain smaller examples.

Use UTC for matching and `Europe/Berlin` for local dates. The [spring week](https://www.smard.de/app/chart_data/4068/DE/4068_DE_quarterhour_1711321200000.json) contains 92 distinct solar readings on 31 March 2024 in Berlin time. The [autumn week](https://www.smard.de/app/chart_data/4068/DE/4068_DE_quarterhour_1729461600000.json) contains 100 on 27 October. Count from one local midnight to the next. An ordinary day has 96.

## SMARD · Bundesnetzagentur

Both chart endpoints returned JSON over HTTPS without credentials. Treat them as website interfaces that may change. The reviewed public material specifies no numeric request limit for these paths. Our policy is one request at a time, at most one per second, with index reuse and respect for `Retry-After`. The two-year limit per file applies to the [download centre](https://www.smard.de/en/downloadcenter/download-market-data/).

```text
GET https://www.smard.de/app/chart_data/{id}/DE/index_{resolution}.json
GET https://www.smard.de/app/chart_data/{id}/DE/{id}_DE_{resolution}_{start_ms}.json
```

1. Read the [index](https://www.smard.de/app/chart_data/4068/DE/index_quarterhour.json) for each series and resolution. Pick the last file start at or before the requested start, then every subsequent file start before the requested end. Flag missing coverage if the first file is unavailable.
2. Use each start as `start_ms` and keep only readings inside the interval. The [sample week](https://www.smard.de/app/chart_data/4068/DE/4068_DE_quarterhour_1717970400000.json) starts at midnight in Berlin on 10 June, or 22:00 UTC on 9 June. Use the actual index across clock changes instead of advancing by 168 hours.

| Field | Type, meaning and use |
| --- | --- |
| `id`, `DE`, `resolution` | URL parameters defining series, region and interval length |
| `timestamps[]`, `start_ms` | Integer Unix milliseconds identifying source files |
| `meta_data.version` | Integer file version for detecting format changes |
| `meta_data.created` | File creation time in Unix milliseconds for tracking revisions |
| `series[][0]` | Start of the delivery interval in Unix milliseconds for matching observations |
| `series[][1]` | Numeric reading with units below. Treat null as missing |

| ID | Field | Purpose |
| --- | --- | --- |
| [4068](samples/smard-4068.json) | `solar_mwh` | Solar generation compared with sunlight |
| [4067](samples/smard-4067.json) | `wind_onshore_mwh` | Wind generation on land compared with wind speed |
| [1225](samples/smard-1225.json) | `wind_offshore_mwh` | Separate offshore generation to examine geographical differences |
| [410](samples/smard-410.json) | `grid_load_mwh` | [Grid load](https://www.smard.de/page/en/wiki-article/6078/6036/electricity-consumption) as a demand indicator, excluding consumption invisible to the grid |
| [4169](samples/smard-4169.json) | `day_ahead_eur_per_mwh` | Germany–Luxembourg delivery price, including negative values |

Identify each observation by series, region, resolution and interval start. File creation time can change on revision. For each energy series sum four complete `quarterhour` readings in MWh per hour.

Price indexes responded for `quarterhour`, `hour`, `day`, `week`, `month` and `year`. Use `hour` for 2024. Split any range crossing `2025-09-30T22:00Z` at that instant. From then on use `quarterhour` and average four complete rates in €/MWh with equal time weights. This gives a time average independent of trading volume. [Market change](https://www.smard.de/en/15-minute-wholesale-prices-available-218078) · [Transition week](https://www.smard.de/app/chart_data/4169/DE/4169_DE_quarterhour_1759096800000.json)

## Open-Meteo · ERA5

[Live request](https://archive-api.open-meteo.com/v1/archive?latitude=53.55,52.52,48.14&longitude=9.99,13.41,11.58&start_date=2024-06-15&end_date=2024-06-16&hourly=temperature_2m,wind_speed_10m,shortwave_radiation&models=era5&timezone=GMT&wind_speed_unit=kmh&temperature_unit=celsius&timeformat=iso8601) · [Full response](samples/open-meteo.json) · [Historical Weather API](https://open-meteo.com/en/docs/historical-weather-api)

```text
GET https://archive-api.open-meteo.com/v1/archive
```

The free non-commercial API requires no key. Keep usage below 600 calls per minute, 5,000 per hour and 10,000 per day. The published monthly allowance is 300,000. Budget for request size and location count. [Terms](https://open-meteo.com/en/terms) · [Quotas](https://open-meteo.com/en/pricing)

- Set `models=era5` for a consistent hourly reanalysis on a 0.25° grid (roughly 25 km), available from 1940. Reanalysis combines observations with a weather model. Allow seven days for daily processing because ERA5 typically lags by five days and the last hour needs the following midnight.
- Use inclusive `start_date` and `end_date` (YYYY-MM-DD) from the first of each month through the first of the next. Only use the extra midnight radiation reading for the previous month's final hour. Request `timezone=GMT` and `timeformat=iso8601`. Interpret timestamps without an offset as UTC under these settings.
- Request the three `hourly` variables below with `temperature_unit=celsius` and `wind_speed_unit=kmh`. Daily summaries lose the timing needed for electricity comparisons.

| Location | Requested latitude, longitude | Returned grid point | Coverage |
| --- | --- | --- | --- |
| `hamburg` | 53.55, 9.99 | 53.5, 10.0 | North, near the coast |
| `berlin` | 52.52, 13.41 | 52.5, 13.5 | Eastern interior |
| `munich` | 48.14, 11.58 | 48.25, 11.5 | South |

Send paired WGS84 `latitude` and `longitude` lists in this order. A single location returns an object, multiple locations return a list of objects. Match each position against the expected grid point. A reading is identified by location ID, model and UTC time. Calculate the unweighted mean of each weather variable only when all three locations are present.

| Response field | Meaning and use |
| --- | --- |
| `latitude`, `longitude` | Model coordinates in degrees for matching the city |
| `elevation` | Height in metres for interpreting local temperature differences |
| `timezone`, `timezone_abbreviation`, `utc_offset_seconds` | Zone name, abbreviation and offset in seconds. Expect GMT and zero offset |
| `generationtime_ms` | Server processing duration in milliseconds, retained for diagnostics |
| `hourly_units` | Format and unit for each array, checked before calculation |
| `hourly.time[]` | ISO 8601 labels shared by the same positions in all arrays |
| `hourly.temperature_2m[]` | Air temperature at 2 m in °C at hour start, compared with demand |
| `hourly.wind_speed_10m[]` | Wind speed at 10 m in km/h at hour start, compared with wind generation |
| `hourly.shortwave_radiation[]` | Mean radiation on a horizontal surface in W/m² over the preceding hour, compared with solar generation |

## Raw examples and verification

The [index excerpt](samples/smard-index.json) covers three file starts. The solar file includes all 672 intervals in the week. Wind, load and price samples retain the original metadata and only the hour starting 15 June 2024 at 12:00 UTC. The weather response includes all 432 measurements for three cities, three variables and 48 hours on 15–16 June. Below are excerpts from onshore wind and Hamburg's `hourly` object.

```json
{
  "meta_data": {"version": 1, "created": 1742246632051},
  "series": [[1718452800000, 3096.25], [1718453700000, 3007.5]]
}
```

```json
{
  "time": ["2024-06-15T12:00", "2024-06-15T13:00"],
  "temperature_2m": [16.3, 16.9],
  "wind_speed_10m": [23.2, 24.3],
  "shortwave_radiation": [708, 583]
}
```

Run from the repository root with Python 3.11 or newer. The three offline checks use the saved files. Live values can change after revisions, and server processing time varies by request.

```sh
python -B -m unittest discover -s tests -v
```

[Bundesnetzagentur | SMARD.de](https://www.smard.de/en/datennutzung) · [Open-Meteo](https://open-meteo.com/) · ECMWF ERA5 / Copernicus · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
