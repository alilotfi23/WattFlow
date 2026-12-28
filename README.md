**English** · [Deutsch](README.de.md)

# WattFlow

**How can the price of electricity fall below zero?**

WattFlow puts Germany’s weather, wind and solar power, electricity use and wholesale prices on the same clock. Pick any hour on the dashboard and you can see how much electricity the country produced from wind and sunshine, how much it used and what buyers paid for delivery that hour.

[How it works](#where-the-numbers-come-from) · [Start the dashboard](#start-the-dashboard) · [Airflow](#what-runs-automatically) · [Weekly findings](#what-the-week-shows) · [Project structure](#project-structure) · [Technical guide](#technical-guide)

[![Grafana dashboard showing German wind and solar generation, electricity prices, weather and demand for 10–16 June 2024](docs/images/grafana.png)](docs/images/grafana.png)

**Grafana · 10–16 June 2024.** In the first wide chart, find Saturday (`06/15`). Around noon, the green line (wind and solar generation, left scale) is near its peak while the purple line (price, right scale) dips below zero. Noon UTC on the chart was 14:00 in Germany. Click the image to enlarge it.

## Three hours on the same Saturday

On **15 June 2024**, the price for afternoon delivery dipped below zero. By late evening it was positive again. Here are three hours from the same day, in German local time.

| Time in Germany | Wind and solar energy | Wholesale price per MWh |
| --- | ---: | ---: |
| 02:00–03:00 | 19,462.75 MWh | €29.97 |
| **14:00–15:00** | **45,564.75 MWh** | **−€80.01** |
| 22:00–23:00 | 17,012.00 MWh | €64.30 |

**What does a negative price mean?** Electricity is traded in advance. In the day-ahead auction, buyers and sellers agree on prices for the following day. At −€80.01, a seller paid a buyer €80.01 to take one megawatt-hour (MWh) of electricity during that hour. One MWh equals 1,000 kilowatt-hours, the unit you see on a household bill. Your own bill depends on your contract.

The afternoon hour had more than twice as much wind and solar electricity as the evening hour. Was that pattern common? WattFlow lets you compare all 168 hours of the week. Demand, other generators and the weather forecast available at the auction also matter.

## Where the numbers come from

**SMARD** reports how much electricity Germany generated and used, and the price agreed for each delivery period in the Germany–Luxembourg market. **Open-Meteo** provides historical weather estimates from a model called ERA5. We use three points near Hamburg, Berlin and Munich to sample the north, east and south.

Python collects both sets of readings. PostgreSQL stores them in two tables in one database. The calculation tool dbt groups both sets by hour. Grafana draws the charts from the combined table.

**How do the clocks match?** The common clock is UTC, which has no daylight-saving changes. On 15 June, Berlin was two hours ahead. So 14:00 in the first table and 12:00 UTC in the calculation below are the same moment.

```mermaid
flowchart TB
    S["SMARD<br/>Power and prices"] -->|Python| E[("PostgreSQL<br/>Electricity readings")]
    W["Open-Meteo<br/>Weather in three cities"] -->|Python| M[("PostgreSQL<br/>Weather readings")]
    E --> A["dbt · Hourly energy<br/>and price"]
    M --> B["dbt · Hourly averages<br/>across three cities"]
    A --> J["Join by UTC hour<br/>One row per hour"]
    B --> J
    J --> G["Grafana<br/>Compare the curves"]
    classDef source fill:#e0f2fe,stroke:#0369a1,color:#0c4a6e
    classDef result fill:#ccfbf1,stroke:#0f766e,color:#134e4a
    class S,W source
    class J,G result
```

**Why average the cities first?** Imagine a spreadsheet with a row for each city. If you copy Germany’s electricity total into all three rows and add the column, you get three times the real amount. WattFlow averages each weather measurement first and then adds the national figures once.

### Where did 45,564.75 MWh come from?

Take the afternoon hour from the table above. SMARD gives four separate amounts of solar energy for that hour. Add them to get the solar total.

| Time in UTC | Solar energy in Germany |
| --- | ---: |
| 12:00–12:15 | 8,003.00 MWh |
| 12:15–12:30 | 7,933.50 MWh |
| 12:30–12:45 | 7,867.00 MWh |
| 12:45–13:00 | 7,717.75 MWh |
| **Full hour** | **31,521.25 MWh** |

Add **12,282.25 MWh** of [onshore wind](docs/data-sources/samples/smard-4067.json) and **1,761.25 MWh** of [offshore wind](docs/data-sources/samples/smard-1225.json). Together with solar, that gives **45,564.75 MWh**. The price for this delivery hour was already quoted per megawatt-hour.

The weather side uses an average. Sunlight is measured in watts per square metre (W/m²). The three readings below give **(583 + 599 + 321) ÷ 3 = 501 W/m²**.

| Location | Air temperature at 12:00 UTC | Wind at 12:00 UTC | Average sunlight from 12:00 to 13:00 UTC |
| --- | ---: | ---: | ---: |
| Hamburg | 16.3 °C | 23.2 km/h | 583 W/m² |
| Berlin | 19.6 °C | 21.1 km/h | 599 W/m² |
| Munich | 17.3 °C | 15.8 km/h | 321 W/m² |

**Why look at two weather timestamps?** Temperature and wind describe a moment. For this example we use the start of the hour. Sunlight is the average over the preceding hour, so the value labelled 13:00 describes 12:00–13:00. In Hamburg, reading the 12:00 entry instead would give 708 W/m² in place of 583 W/m².

<details>
<summary>Check the original files in your browser</summary>

You can check the example in a browser. The source files use **JSON**, a text format that groups information under names and stores lists inside square brackets.

1. Open the [solar generation file](docs/data-sources/samples/smard-4068.json) and search for `1718452800000`. That number is the start of the hour, measured in milliseconds since 1 January 1970 UTC. Each pair under `series` contains a start time and the energy generated in the following 15 minutes.
2. Add the value from that pair and the next three values. Together they cover 60 minutes and give 31,521.25 MWh.
3. Find the same timestamp in the [price sample](docs/data-sources/samples/smard-4169.json). The value is already the rate for that hour.
4. Open the [weather sample](docs/data-sources/samples/open-meteo.json). The three groups represent Hamburg, Berlin and Munich in that order. Under `hourly`, read each list like a column in a spreadsheet. The same position in each list belongs to the same timestamp.

[Source guide, field definitions and live requests](docs/data-sources/README.md) · [Sample files](docs/data-sources/samples/) · [Test code](tests/test_phase1_samples.py)

</details>

## What the week shows

From **10 to 16 June 2024 UTC**, Germany generated **4,406 gigawatt-hours** (GWh, each equal to 1,000 MWh) from wind and solar. The Germany–Luxembourg day-ahead price averaged **€63.94/MWh** and fell below zero in **20 of 168 hours**. Hours with more wind and solar generation tended to have lower prices.

More sunshine usually went with more solar electricity. Wind speed on land also tracked onshore output, though less closely. Warmer hours showed only a weak link with electricity use. These figures describe a single week. The auction happened before the actual weather was known.

<details>
<summary>See all seven correlations and reproduce the results</summary>

The table compares measurements for the same delivery hour. A Pearson correlation close to +1 means the values tend to rise together. A value close to −1 means they tend to move in opposite directions. A value near zero indicates a weak linear relationship.

| Hourly comparison | Correlation |
| --- | ---: |
| Sunlight and solar generation | +0.974 |
| Wind speed and onshore wind generation | +0.602 |
| Temperature and grid load | +0.178 |
| Sunlight and price | −0.395 |
| Wind speed and price | −0.515 |
| Temperature and price | −0.305 |
| Combined wind and solar output vs. price | −0.649 |

The daily cycle accounts for part of the strong sunlight relationship. Both sunlight and solar output approach zero at night. This single June week cannot describe winter demand or establish how much a change in wind would move prices. The weather figures give Hamburg, Berlin and Munich equal weight. National generation depends on where turbines and panels are installed.

After starting Compose, reproduce the table with the [reference query](sql/reference_week.sql). The dates stay fixed even after Airflow loads additional days. Data providers may revise historical observations.

```sh
docker compose cp sql/reference_week.sql postgres:/tmp/reference_week.sql
docker compose exec -T postgres psql -U grafana_reader -d wattflow -f /tmp/reference_week.sql
```

</details>

## Start the dashboard

You can follow the examples on this page without installing anything. To explore the charts yourself, use a computer with internet access and these three tools.

| Tool | What it does here | Check in a terminal |
| --- | --- | --- |
| [Git](https://git-scm.com/downloads) | Copies the project to your computer | `git --version` |
| [Python](https://www.python.org/downloads/) 3.11+ | Creates local passwords | `python --version` |
| [Docker Compose](https://docs.docker.com/compose/install/) v2+ | Runs the database, scheduled jobs and charts together | `docker compose version` |

### 1. Get the project

Start Docker with Linux containers. Open PowerShell on Windows or Terminal on macOS or Linux. Run each line separately. The first line downloads WattFlow. The second moves you into the new folder, where you will run the remaining commands.

```sh
git clone https://github.com/alilotfi23/WattFlow.git
cd WattFlow
```

### 2. Create passwords and start the services

```sh
python scripts/setup_env.py
docker compose up --build --wait --wait-timeout 600
```

If your Python command is `python3` or `py`, use that name in place of `python`. The [setup script](scripts/setup_env.py) creates a private file called `.env` in the project folder. Keep it for subsequent visits. Docker then downloads the software, loads the week of 10–16 June 2024 and checks the calculations. The first run can take several minutes.

### 3. Find the negative price

1. Open [Grafana](http://127.0.0.1:3000/d/wattflow) on the same computer. Sign in as `admin`. Open `.env` in a text editor and copy only the value after `GRAFANA_PASSWORD=`.
2. The top row shows total wind and solar energy, average price and the number of hours with a negative price. For the sample week, look for **20 negative hours**.
3. In **Renewable generation and market price**, hover over **15 June at 12:00 UTC**. That is the 14:00 row above. Read energy on the left axis and price on the right. Expect about **45.56 GWh** and **−€80.01/MWh**.
4. Follow the same hour in the three charts below. They compare sunlight with solar generation, wind speed with onshore generation, and temperature with demand. Change the date picker to explore other weeks you have loaded.

### Stop and restart

Run `docker compose down` to stop the services. Docker keeps the database in named storage volumes. Next time, open the WattFlow folder and run `docker compose up --build --wait --wait-timeout 600` again. The same hour can be loaded again without counting it twice.

<details>
<summary>What if the page stays empty or startup stops?</summary>

| Symptom | What to check |
| --- | --- |
| Docker cannot connect | Start Docker and wait for `docker info` to show a server. |
| A port is busy | Check whether another program is using 3000 or 8080. |
| The first load stopped | Run `docker compose ps -a`. The one-time import called `bootstrap` should show `Exited (0)`. For another exit code, read `docker compose logs bootstrap` and retry after correcting the cause. |
| Grafana shows no data | Select 10–16 June 2024 UTC. Run `python scripts/check_dashboard.py` to check all seven panels. |

</details>

## What runs automatically

**On the first start**, Docker Compose starts PostgreSQL. A one-time job called `bootstrap` downloads and checks the example week. When that job succeeds, Grafana and Airflow can start. Grafana reads the results using an account that can only view the reporting tables.

**Every day at 06:00 UTC**, Airflow starts the following four tasks. The schedule leaves seven days for weather data to arrive. For example, on 8 January it processes 1 January. A manual run can request up to seven older days at once.

```mermaid
flowchart TD
    A["Choose the dates<br/>resolve_window"] --> B["Save both sources<br/>ingest"]
    B --> C{"Are the source data valid?<br/>check_raw"}
    C -->|Yes| D["Build and test tables<br/>build"]
    C -->|No| F["Stop and report the error"]
    D -->|Checks pass| E["Run complete"]
    D -->|Error| F
    style E fill:#ccfbf1,stroke:#0f766e,color:#134e4a
    style F fill:#ffe4e6,stroke:#be123c,color:#881337
```

[![Airflow graph of the successful wattflow_daily run, from choosing the dates to building the reporting tables](docs/images/airflow.png)](docs/images/airflow.png)

**Airflow · Inside a successful run.** The four green checks show that all four tasks succeeded. The extra lines from `resolve_window` carry the same dates to each task. The panel on the right shows when `ci_week` ran. Under **Conf**, you can see which days it processed, starting on 10 June and stopping just before 17 June.

If a download fails, Airflow can retry the import twice. If a quarter-hour is missing, the source check stops the run before the tables are rebuilt. A later model check can fail after individual tables have changed. Check the run result before relying on a new report.

<details>
<summary>Open Airflow and load another week</summary>

Open [Airflow](http://127.0.0.1:8080). Read the local login details privately using the first command. The second asks Airflow to load 24–30 October 2024. The end date marks the first day excluded from the request.

```sh
docker compose exec airflow cat /opt/airflow/simple_auth_manager_passwords.json.generated
docker compose exec airflow airflow dags trigger wattflow_daily --conf '{"start":"2024-10-24","end":"2024-10-31"}'
```

Open `wattflow_daily`, wait for all four tasks to succeed, then select those dates in Grafana. This is a useful week to inspect because Germany switched back to winter time on 27 October.

</details>

## Project structure

`WattFlow/` is the folder you get when you clone the project. Indentation shows what belongs inside each folder. This tree highlights the main files and groups related tests and samples by folder.

```text
WattFlow/
├── README.md                     English guide
├── README.de.md                  German guide
├── docker-compose.yml            Starts the services together
├── Dockerfile                    Builds the Python and Airflow environments
├── docker/
│   └── init.sql                  Creates database users and permissions
├── scripts/
│   ├── setup_env.py              Generates local passwords in .env
│   └── check_dashboard.py        Checks all seven Grafana panels
├── wattflow/
│   ├── bootstrap.py              Loads the example week on startup
│   ├── sources.py                Reads electricity and weather data
│   ├── http.py                   Retries interrupted downloads
│   ├── ingest.py                 Saves readings in PostgreSQL
│   └── orchestration.py          Chooses dates and runs each processing step
├── sql/
│   ├── raw.sql                   Defines tables for incoming data
│   └── reference_week.sql        Reproduces the figures in this guide
├── dbt/
│   ├── dbt_project.yml           Configures the data models
│   ├── profiles.yml              Reads database settings from the environment
│   ├── models/
│   │   ├── staging/              Gives incoming fields consistent names and times
│   │   └── marts/                Builds tables for hourly comparisons
│   ├── tests/                    Checks the data stored in PostgreSQL
│   └── analyses/                 Calculates correlations across loaded hours
├── dags/
│   └── wattflow_daily.py         Schedules tasks and sets their order
├── grafana/
│   ├── dashboards/wattflow.json  Defines the charts and their queries
│   └── provisioning/             Connects Grafana to PostgreSQL and loads the dashboard
├── tests/                        Tests Python code and selected database results
├── docs/
│   ├── images/                   Grafana and Airflow screenshots for both guides
│   └── data-sources/samples/     Real examples from both data sources
├── .github/workflows/ci.yml      Runs automated checks and publishes releases
└── .releaserc.json               Sets the rules for version numbers
```

**Follow one number through the project.** To see where the solar energy figure on the dashboard comes from, open these files in order.

1. [Solar readings](docs/data-sources/samples/smard-4068.json) show the original 15-minute values. The [source guide](docs/data-sources/README.md) explains the numbers in each pair.
2. [Hourly electricity](dbt/models/marts/fct_electricity_hourly.sql) adds four readings to calculate `solar_mwh`.
3. [The combined table](dbt/models/marts/energy_weather_hourly.sql) places that total beside the weather and price for the same hour.
4. In the [dashboard file](grafana/dashboards/wattflow.json), search for `solar_mwh`. Dividing by 1,000 converts the hourly total from MWh to GWh for the chart.

<details>
<summary>Which requirements file do I need?</summary>

Docker installs these packages during the build. For a manual installation, [requirements.txt](requirements.txt) covers data collection, [requirements-dbt.txt](requirements-dbt.txt) covers the models, [requirements-dev.txt](requirements-dev.txt) adds testing tools, and [requirements-airflow.txt](requirements-airflow.txt) belongs in the separate scheduler environment.

</details>

## Technical guide

The Docker instructions above are enough to use WattFlow. Open a section below to inspect a component, run it independently or reproduce a calculation.

<details>
<summary>Which tool does what?</summary>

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

The [Compose file](docker-compose.yml) starts four services. The [dashboard](grafana/dashboards/wattflow.json) comes with the project. [GitHub Actions](.github/workflows/ci.yml) runs checks on pull requests and exercises the full stack on pushes.

</details>

<details>
<summary>Decisions that change the answer</summary>

- **Define renewable output precisely.** The comparison covers solar, onshore wind and offshore wind. Hydropower and biomass are outside this measure. Wind measured ten metres above land is only a rough indicator of wind at turbine height or at sea.
- **Use a common clock.** A local day in Germany can have 23, 24 or 25 hours. Storing UTC preserves both occurrences of the repeated hour in autumn. Convert to Berlin time for display.
- **Distinguish zero from missing data.** Zero solar generation at night and negative market prices can be valid. A missing quarter-hour leaves the hourly energy total incomplete.
- **Match units to the calculation.** Add energy quantities. For four equal-length price intervals, take their arithmetic mean to describe the average hourly rate. The day-ahead market moved to 15-minute trading on 1 October 2025.

</details>

<details>
<summary>Run the example checks</summary>

Install Python 3.11 or newer and open a terminal in the folder containing this README. The checks read the bundled samples offline using only the Python standard library.

```sh
python -B -m unittest discover -s tests -p "test_phase1_samples.py" -v
```

Expect three checks and `OK`. They verify the electricity timestamps and values, the solar total and negative price, and the weather measurements used above. A failure identifies which part of the example disagrees with the stored files. These checks cover the sample files only.

[Source guide, field definitions and live requests](docs/data-sources/README.md) · [Sample files](docs/data-sources/samples/) · [Test code](tests/test_phase1_samples.py)

</details>

<details>
<summary>Load real data into PostgreSQL</summary>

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
ruff check wattflow dags scripts tests
```

For the PostgreSQL test, set `TEST_DATABASE_URL` to a separate disposable database without a `raw` schema. The test rolls back its changes and skips when the variable is absent. It verifies repeat loads, corrections and rollback after a deliberately failed write. [Loader](wattflow/ingest.py) · [API readers](wattflow/sources.py) · [HTTP retries](wattflow/http.py) · [Tests](tests/test_ingest.py)

</details>

<details>
<summary>Build the hourly tables with dbt</summary>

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

</details>

<details>
<summary>Check data quality</summary>

Use `dbt build` for a checked run. A failing test returns a nonzero exit code. Treat the run as successful only after the command finishes successfully. dbt can commit individual tables before a later check fails. Correct or reload the affected input and repeat the build before using the results.

- [Source checks](dbt/models/staging/sources.yml) catch missing readings, unknown cities, series and units of time. Negative electricity prices and temperatures are valid. Negative wind speed and radiation fail the checks.
- [Table checks](dbt/models/marts/models.yml) verify unique keys and the links between measurements, hours and cities. [Custom SQL checks](dbt/tests/) verify complete delivery days, three cities per hour, Berlin clock changes and agreement between national totals and source readings.
- [Offline Python tests](tests/test_quality.py) inject missing, repeated and invalid observations. A Berlin day can have 92 or 100 quarter-hours. Every full UTC day still has 96.

By default, coverage is checked for each UTC day represented in the source files. For a continuous backfill, pass both dates to detect even a completely absent day. The end date is exclusive. The following example expects 15 June only.

```sh
python -m pytest -q tests/test_quality.py
dbt build --project-dir dbt --profiles-dir dbt --vars "{quality_start: '2024-06-15', quality_end: '2024-06-16'}"
```

**Try a failure without changing data.** If you used the single-day import for 15 June, the test below asks for 16 June as well. It should report 24 missing hours and exit with code 1. The Docker example already includes 16 June. For that setup, change the end to `2024-06-18` to test for a missing 17 June.

```sh
dbt test --project-dir dbt --profiles-dir dbt --select assert_delivery_coverage --vars "{quality_start: '2024-06-15', quality_end: '2024-06-17'}"
```

</details>

<details>
<summary>Schedule daily loads and replay a week</summary>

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

</details>

<details>
<summary>Versioning and releases</summary>

[GitHub Releases](https://github.com/alilotfi23/WattFlow/releases) lists the version tags and generated notes. The [release job](.github/workflows/ci.yml) runs on `main` after both CI jobs succeed. [semantic-release](.releaserc.json) reads the commits since the previous tag. For squash merges, put the intended change type in the final commit title.

| Commit example | Version change from v1.2.3 |
| --- | --- |
| `fix: correct a delivery timestamp` | Patch → v1.2.4 |
| `feat: add offshore wind metrics` | Minor → v1.3.0 |
| `feat(api)!: rename the delivery key` | Major → v2.0.0 |

A `BREAKING CHANGE:` footer also marks a major change. The largest applicable change wins. Documentation-only commits such as `docs: explain units` leave the version unchanged. The tag and GitHub release are the version record for the whole application.

</details>

## Future improvements

- Compare seasons and weekdays over a full year. Recalculate solar correlations for daylight hours to isolate the shared day–night cycle.
- Weight weather observations by installed capacity and include offshore locations to improve the wind estimate.
- Compare archived forecasts available before the auction with actual weather to study the role of forecast errors in price formation.

## Sources and reuse

Electricity data comes from **Bundesnetzagentur | SMARD.de**. See [SMARD data use](https://www.smard.de/en/datennutzung) for attribution and the specific notice on wholesale prices. Weather estimates come from [Open-Meteo](https://open-meteo.com/en/docs/historical-weather-api) using ECMWF ERA5 data via Copernicus, with [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) attribution. WattFlow selected intervals, aligned timestamps and calculated hourly totals. The [repository license](LICENSE) covers the project's own work.
