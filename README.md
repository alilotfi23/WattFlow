**English** · [Deutsch](README.de.md)

# WattFlow

**How do wind, sunshine and temperature relate to renewable electricity generation and electricity prices in Germany?**

Imagine a sunny Saturday. Solar panels are producing electricity across Germany, but many factories are using less power than on a weekday. What happens to the price of electricity? WattFlow brings weather, electricity production, demand and wholesale prices together on one timeline so you can investigate questions like this one hour at a time.

## What the reference week shows

From **10 to 16 June 2024 UTC**, Germany generated **4,406 GWh** from wind and solar. The Germany–Luxembourg day-ahead price averaged **€63.94/MWh** and fell below zero in **20 of 168 hours**. Hours with more wind and solar generation tended to have lower prices.

The table compares measurements for the same delivery hour. A Pearson correlation close to +1 means the values tend to rise together. A value close to −1 means they tend to move in opposite directions. A value near zero indicates a weak linear relationship.

| Hourly comparison | Correlation |
| --- | ---: |
| Sunlight and solar generation | +0.974 |
| Wind speed and onshore wind generation | +0.602 |
| Temperature and grid load | +0.178 |
| Sunlight and price | −0.395 |
| Wind speed and price | −0.515 |
| Temperature and price | −0.305 |
| Wind and solar generation combined and price | −0.649 |

The daily cycle accounts for part of the strong sunlight relationship. Both sunlight and solar output approach zero at night. This single June week cannot describe winter demand or establish how much a change in wind would move prices. The weather figures give Hamburg, Berlin and Munich equal weight. National generation depends on where turbines and panels are installed.

After starting Compose, reproduce the table with the [reference query](sql/reference_week.sql). The dates stay fixed even after Airflow loads additional days. Data providers may revise historical observations.

```sh
docker compose cp sql/reference_week.sql postgres:/tmp/reference_week.sql
docker compose exec -T postgres psql -U grafana_reader -d wattflow -f /tmp/reference_week.sql
```

## Quick start with Docker Compose

Install Git, Python 3.11+ and Docker with the Compose v2 plugin or newer. Use Linux containers. The first run downloads images and a real week of public data. Keep ports 3000 and 8080 free on your computer.

```sh
git clone https://github.com/alilotfi23/WattFlow.git
cd WattFlow
python scripts/setup_env.py
docker compose up --build --wait --wait-timeout 600
```

The [setup script](scripts/setup_env.py) creates random passwords in a private local `.env` file and preserves an existing file. Keep the file with the volumes. Changing a password in the file alone will not rotate an account in an initialized database.

1. Open [WattFlow in Grafana](http://127.0.0.1:3000/d/wattflow). Sign in as `admin` with `GRAFANA_PASSWORD` from `.env`. The dashboard opens on 10–16 June 2024 UTC. Its three summary panels show energy, average price and hours with negative prices. Four charts compare generation and prices, radiation and solar output, wind and onshore output, and temperature and demand. Use the date picker to explore another loaded week.
2. Open [Airflow](http://127.0.0.1:8080) to inspect `wattflow_daily`. Read the local account details privately with `docker compose exec airflow cat /opt/airflow/simple_auth_manager_passwords.json.generated`. The scheduler runs separately from the initial import. The initial `bootstrap` container exits with code 0 after loading and checking the week.
3. Check all seven panels with `python scripts/check_dashboard.py`. If startup fails, inspect `docker compose ps -a` and `docker compose logs bootstrap`. After correcting the problem, repeat the startup command. Use `docker compose down` to stop the stack while keeping the named volumes.

[Compose](docker-compose.yml) runs PostgreSQL on the internal network. Grafana reads the analytics schema with a dedicated role. Airflow uses local standalone mode with its own metadata volume. The [CI workflow](.github/workflows/ci.yml) checks Python and dbt on pull requests and also runs the stack on pushes. The [dashboard definition](grafana/dashboards/wattflow.json) is provisioned automatically. The individual installation instructions below are for running components directly.

## One hour in Germany

On **15 June 2024, from 2 to 3 pm in Berlin** (12:00–13:00 UTC), solar installations across Germany produced **31,521.25 megawatt-hours**. The day-ahead price for that same delivery hour in the Germany–Luxembourg market was **−€80.01 per megawatt-hour**.

- A **megawatt-hour (MWh)** is a quantity of energy. A machine drawing one megawatt for one hour uses one megawatt-hour, or 1,000 kilowatt-hours.
- A **day-ahead price** is agreed the day before the electricity is delivered. A negative wholesale price means sellers pay buyers to take electricity for that delivery period. What households pay depends on their contracts.
- **UTC** is a shared clock that keeps running without daylight-saving changes. Berlin was two hours ahead of UTC that day.

The weather varied across Germany. These estimates come from the ERA5 weather model via Open-Meteo.

| Location | Air temperature at 12:00 UTC | Wind at 12:00 UTC | Average sunlight from 12:00 to 13:00 UTC |
| --- | ---: | ---: | ---: |
| Hamburg | 16.3 °C | 23.2 km/h | 583 W/m² |
| Berlin | 19.6 °C | 21.1 km/h | 599 W/m² |
| Munich | 17.3 °C | 15.8 km/h | 321 W/m² |

One hour shows that high solar output and a negative price can occur together. To understand how often that happens, compare many hours with similar demand, season and time of day. The auction took place before the weather unfolded, so a link between observed weather and prices alone cannot establish cause and effect.

## Follow the numbers yourself

You can check the example in a browser. The source files use **JSON**, a text format that groups information under names and stores lists inside square brackets.

1. Open the [solar generation file](docs/phase-1/samples/smard-4068.json) and search for `1718452800000`. That number is the start of the hour, measured in milliseconds since 1 January 1970 UTC. Each pair under `series` contains a start time and the energy generated in the following 15 minutes.
2. Add the four values below. Each one covers a different part of the hour.
3. Find the same timestamp in the [price sample](docs/phase-1/samples/smard-4169.json). The value is already the rate for that hour.
4. Open the [weather sample](docs/phase-1/samples/open-meteo.json). The three groups represent Hamburg, Berlin and Munich in that order. Under `hourly`, read each list like a column in a spreadsheet. The same position in each list belongs to the same timestamp.

| Time in UTC | Solar energy in Germany |
| --- | ---: |
| 12:00–12:15 | 8,003.00 MWh |
| 12:15–12:30 | 7,933.50 MWh |
| 12:30–12:45 | 7,867.00 MWh |
| 12:45–13:00 | 7,717.75 MWh |
| **Full hour** | **31,521.25 MWh** |

**Why look at two weather timestamps?** Temperature and wind describe a moment. For this example we use the start of the hour. Sunlight is the average over the preceding hour, so the value labelled 13:00 describes 12:00–13:00. In Hamburg, reading the 12:00 entry instead would give 708 W/m² in place of 583 W/m².

## How data travels through WattFlow

A data pipeline is a repeatable sequence of steps. Think of keeping the original receipts, entering their amounts in a spreadsheet, checking the totals and drawing a chart. Here the receipts are readings from two public services.

```mermaid
flowchart TD
    A["Airflow · daily run or backfill"] --> P
    B["Compose · reference week"] --> P
    S["SMARD: electricity and prices"] --> P["Python: collect readings"]
    W["Open-Meteo: weather"] --> P
    P --> R[("PostgreSQL: original records")]
    R --> Q{"Raw checks pass?"}
    Q -->|Yes| D["dbt: align times and units"]
    Q -->|No| F["Fail the run"]
    D --> H[("Hourly tables")]
    H --> T["dbt: test models"]
    T -->|Failure| F
    H --> G["Grafana: read hourly results"]
```

| Component | Purpose in the design |
| --- | --- |
| Python | Requests a time range from each service and labels the returned readings with their source. |
| PostgreSQL | Keeps the original readings in a separate area called `raw` so a result can be traced back to its source. |
| dbt Core | Standardizes field names, units and times. Measurement tables hold quantities and prices. Reference tables describe locations and hours. |
| dbt tests | Check the tables for missing values, repeated records and unexpected gaps. |
| pytest | Checks how the Python logic handles situations such as an incomplete response or a clock change. |
| Apache Airflow | Coordinates daily tasks, retries interrupted requests and schedules a past week for reprocessing. |
| Docker Compose | Describes how the services start together with consistent settings on different computers. |
| GitHub Actions | Runs automated checks when the repository changes so errors can be caught before release. |
| Grafana | Presents aligned time series so a reader can compare weather, production, demand and prices. |

## Decisions that change the answer

- **Keep the geography straight.** Generation and grid load cover Germany. The price covers Germany and Luxembourg. Weather comes from three model grid points. For a national comparison, average the three weather values first. Joining the same national output to three cities and summing it would triple the total.
- **Define renewable output precisely.** The comparison covers solar, onshore wind and offshore wind. Hydropower and biomass are outside this measure. Wind measured ten metres above land is only a rough indicator of wind at turbine height or at sea.
- **Use a common clock.** A local day in Germany can have 23, 24 or 25 hours. Storing UTC preserves both occurrences of the repeated hour in autumn. Convert to Berlin time for display.
- **Distinguish zero from missing data.** Zero solar generation at night and negative market prices can be valid. A missing quarter-hour leaves the hourly energy total incomplete.
- **Match units to the calculation.** Add energy quantities. For four equal-length price intervals, take their arithmetic mean to describe the average hourly rate. The day-ahead market moved to 15-minute trading on 1 October 2025.

## Load real data into PostgreSQL

Use Python 3.11+ and a PostgreSQL database (tested with PostgreSQL 17). The database role needs permission to create the `raw` schema and tables. Open the repository folder in a terminal and create a virtual environment.

```sh
python -m venv .venv
```

Activate it with `.venv\Scripts\Activate.ps1` in PowerShell or `source .venv/bin/activate` in Bash. Set the environment variable `DATABASE_URL` using your secret manager. Its format is `postgresql://USER:PASSWORD@HOST:PORT/DATABASE`. The process reads environment variables directly. Keep credentials out of Git.

```sh
python -m pip install -r requirements.txt
python -m wattflow.ingest --start 2024-06-15 --end 2024-06-16
```

Dates are UTC. The start is included and the end is excluded. Select 1–366 days per run. Use historical dates with at least seven days of delay for ERA5. The loader fetches both sources into memory before writing. It [creates the tables](sql/raw.sql) automatically and commits both together. An incomplete response or failed write stops the run with a nonzero exit code. Temporary HTTP failures get up to three retries. If the server requests a wait above two minutes, rerun later.

On an empty database the example writes 408 rows to `raw.smard` and 75 to `raw.weather`. Each city has 24 hourly observations plus the following midnight for sunlight. Adjacent runs share that boundary record. Repeat the command with unchanged source values and metadata to see `smard_changed=0 weather_changed=0`. Corrected records update the same keys. Changes in weather API processing time alone are ignored.

### Test the loader

```sh
python -m pip install -r requirements-dev.txt
python -m pytest -q
ruff check wattflow tests
```

For the PostgreSQL test, set `TEST_DATABASE_URL` to a separate disposable database without a `raw` schema. The test rolls back its changes and skips when the variable is absent. It verifies repeat loads, corrections and rollback after a deliberately failed write. [Loader](wattflow/ingest.py) · [API readers](wattflow/sources.py) · [HTTP retries](wattflow/http.py) · [Tests](tests/test_ingest.py)

## Build the hourly tables with dbt

After loading the raw data, install the separately pinned dbt tools in your active environment. Use the same PostgreSQL database for both steps. dbt reads the individual connection settings from the environment through the [profile](dbt/profiles.yml).

| Variable | Value |
| --- | --- |
| `PGHOST`, `PGPORT` | Server and port (default 5432) |
| `PGDATABASE`, `PGUSER` | Database and role with read access to `raw` and permission to create and manage `analytics` |
| `DBT_ENV_SECRET_PGPASSWORD` | Database password supplied by your secret manager |
| `PGSSLMODE` | Connection security mode (default `prefer`) |

Run these commands from the repository root. Rebuild after each import to refresh the tables.

```sh
python -m pip install -r requirements-dbt.txt
dbt parse --project-dir dbt --profiles-dir dbt
dbt compile --project-dir dbt --profiles-dir dbt
dbt build --project-dir dbt --profiles-dir dbt
```

The two [staging views](dbt/models/staging/) standardize source columns. The [reporting tables](dbt/models/marts/) use the following levels of detail.

| Table in `analytics` | One row represents |
| --- | --- |
| `dim_hour` | One hour present in SMARD, with Berlin time and UTC offset |
| `dim_location` | One requested city and its coordinates |
| `fct_electricity_hourly` | One hour of national production, load and market prices |
| `fct_weather_hourly` | One city in one delivery hour |
| `energy_weather_hourly` | One delivery hour with national figures and three-city weather means |

A missing quarter-hour leaves that energy value empty. An incomplete set of cities leaves the corresponding weather mean empty. The closing midnight supplies radiation without adding an extra delivery hour. Use the following SQL in a PostgreSQL client to inspect the worked example. The explicit UTC conversion keeps the display independent of your local time zone.

```sql
select hour_utc at time zone 'UTC' as delivery_utc,
       mean_radiation_w_m2, mean_wind_speed_kmh, mean_temperature_c,
       solar_mwh, wind_onshore_mwh, wind_offshore_mwh,
       grid_load_mwh, day_ahead_eur_per_mwh
from analytics.energy_weather_hourly
where hour_utc = timestamptz '2024-06-15 12:00:00+00';
```

The result should contain one row with 501 W/m², 31,521.25 MWh of solar energy and a price of −80.01 €/MWh. For correlations across all loaded hours, run the SQL generated from [weather_relationships.sql](dbt/analyses/weather_relationships.sql) at `dbt/target/compiled/wattflow/analyses/weather_relationships.sql` after compilation. A correlation near +1 indicates that two values tend to rise together. A value near −1 indicates opposite directions. The choice of dates matters.

### Reproduce the reference checks

Load these two windows in addition to the June example. Install the development dependencies above and set `MODEL_TEST_DATABASE_URL` to the database containing the models. The [read-only checks](tests/test_models.py) compare the June example, the repeated hour in October and the first four quarter-hour prices after the market change. Historical corrections may change the reference values.

```sh
python -m wattflow.ingest --start 2024-10-26 --end 2024-10-28
python -m wattflow.ingest --start 2025-09-30 --end 2025-10-02
dbt build --project-dir dbt --profiles-dir dbt
python -m pytest tests/test_models.py -q
```

## Check data quality

Use `dbt build` for a checked run. A failing test returns a nonzero exit code. Treat the run as successful only after the command finishes successfully. dbt can commit individual tables before a later check fails. Correct or reload the affected input and repeat the build before using the results.

- [Source checks](dbt/models/staging/sources.yml) catch missing readings, unknown cities, series and units of time. Negative electricity prices and temperatures are valid. Negative wind speed and radiation fail the checks.
- [Table checks](dbt/models/marts/models.yml) verify unique keys and the links between measurements, hours and cities. [Custom SQL checks](dbt/tests/) verify complete delivery days, three cities per hour, Berlin clock changes and agreement between national totals and source readings.
- [Offline Python tests](tests/test_quality.py) inject missing, repeated and invalid observations. A Berlin day can have 92 or 100 quarter-hours. Every full UTC day still has 96.

By default, coverage is checked for each UTC day represented in the source files. For a continuous backfill, pass both dates to detect even a completely absent day. The end date is exclusive. The following example expects 15 June only.

```sh
python -m pytest -q tests/test_quality.py
dbt build --project-dir dbt --profiles-dir dbt --vars "{quality_start: '2024-06-15', quality_end: '2024-06-16'}"
```

**Try a failure without changing data.** In a database containing only the June example, extend the expected end to 17 June. The read-only test below should report 24 missing hours on 16 June and exit with code 1. If that day is already loaded, choose another missing date.

```sh
dbt test --project-dir dbt --profiles-dir dbt --select assert_delivery_coverage --vars "{quality_start: '2024-06-15', quality_end: '2024-06-17'}"
```

## Schedule daily loads and replay a week

The [Airflow DAG](dags/wattflow_daily.py) starts at **06:00 UTC every day**. On 8 January it loads 1 January, giving ERA5 seven calendar days to publish. The original run timestamp fixes the window even if a retry crosses midnight. Airflow queues runs one at a time because they share the same reporting tables. Automatic catchup is disabled. Use explicit dates to replace a missed run.

| Task | Responsibility |
| --- | --- |
| `resolve_window` | Select one UTC day or validate a manual window of 1–7 days. Only dates are passed between tasks. |
| `ingest` | Load both sources atomically. Allow two retries with exponential backoff starting at five minutes. |
| `check_raw` | Run source checks for the requested dates. A failed check blocks the build. |
| `build` | Execute dbt models and quality checks. Investigate failures before rerunning. |

### Local Airflow setup

Use Linux with Python 3.11 for these commands. On Windows, use a Linux environment such as WSL2. Create the data environment above inside Linux first. Set the ingestion and dbt variables for the same database. Keep Airflow in its own virtual environment to isolate its dependencies. Run from the repository root in Bash.

```bash
python3.11 -m venv .airflow-venv
.airflow-venv/bin/python -m pip install -r requirements-airflow.txt \
  --constraint https://raw.githubusercontent.com/apache/airflow/constraints-3.4.1/constraints-3.11.txt

export AIRFLOW_HOME="$PWD/.airflow-home"
export AIRFLOW__CORE__DAGS_FOLDER="$PWD/dags"
export AIRFLOW__CORE__LOAD_EXAMPLES=False
export AIRFLOW__API__HOST=127.0.0.1
export PYTHONPATH="$PWD"
export WATTFLOW_BIN="$PWD/.venv/bin"
.airflow-venv/bin/airflow standalone
```

Open [local Airflow](http://127.0.0.1:8080), sign in using the local setup instructions and enable `wattflow_daily`. For a manual run, open a second terminal at the same path and repeat the exports. Keep database credentials in the worker environment. Standalone mode is for local development. [Airflow setup](https://airflow.apache.org/docs/apache-airflow/stable/start.html) · [Installation](https://airflow.apache.org/docs/apache-airflow/stable/installation/installing-from-pypi.html)

```bash
.airflow-venv/bin/airflow dags trigger wattflow_daily \
  --conf '{"start":"2024-10-24","end":"2024-10-31"}'
```

This loads 24–30 October inclusive, a week containing the autumn clock change. Wait for all four tasks to succeed. Trigger the same dates again to verify replay. On an empty database expect 2,856 electricity rows, 507 raw weather rows including the closing midnight, 504 city-hours and 168 national hours. With unchanged sources, the second ingestion logs both change counts as zero. For longer periods, submit successive windows with the previous end as the next start.

Run `python -m pytest -q tests/test_orchestration.py` in the development environment. The graph test also needs the Airflow SDK. To run it in the Airflow environment, install pytest there with the same constraints and use `.airflow-venv/bin/python -m pytest -q tests/test_orchestration.py`. [Worker commands](wattflow/orchestration.py) · [Tests](tests/test_orchestration.py)

## Run the example checks

Install Python 3.11 or newer and open a terminal in the folder containing this README. The checks read the bundled samples offline using only the Python standard library.

```sh
python -B -m unittest discover -s tests -v
```

Expect three checks and `OK`. They verify the electricity timestamps and values, the solar total and negative price, and the weather measurements used above. A failure identifies which part of the example disagrees with the stored files. These checks cover the sample files only.

[Source guide, field definitions and live requests](docs/phase-1/README.md) · [Sample files](docs/phase-1/samples/) · [Test code](tests/test_phase1_samples.py)

## Versioning and releases

[GitHub Releases](https://github.com/alilotfi23/WattFlow/releases) contains the version tags and generated notes. The [release job](.github/workflows/ci.yml) runs on `main` after both CI jobs succeed. [semantic-release](.releaserc.json) reads the commits since the previous tag. For squash merges, put the intended change type in the final commit title.

| Commit example | Version change from v1.2.3 |
| --- | --- |
| `fix: correct a delivery timestamp` | Patch → v1.2.4 |
| `feat: add offshore wind metrics` | Minor → v1.3.0 |
| `feat(api)!: rename the delivery key` | Major → v2.0.0 |

A `BREAKING CHANGE:` footer also marks a major change. The largest applicable change wins. Documentation-only commits such as `docs: explain units` leave the version unchanged. The tag and GitHub release are the version record for the whole application.

## Future improvements

- Compare seasons and weekdays over a full year. Recalculate solar correlations for daylight hours to isolate the shared day–night cycle.
- Weight weather observations by installed capacity and include offshore locations to improve the wind estimate.
- Compare archived forecasts available before the auction with actual weather to study the role of forecast errors in price formation.

## Sources and reuse

Electricity data comes from **Bundesnetzagentur | SMARD.de**. See [SMARD data use](https://www.smard.de/en/datennutzung) for attribution and the specific notice on wholesale prices. Weather estimates come from [Open-Meteo](https://open-meteo.com/en/docs/historical-weather-api) using ECMWF ERA5 data via Copernicus, with [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) attribution. WattFlow selected intervals, aligned timestamps and calculated hourly totals. The [repository license](LICENSE) covers the project's own work.
