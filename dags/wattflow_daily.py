"""Airflow entry point for scheduled loads and explicitly requested backfills."""

from datetime import UTC, datetime, timedelta

from airflow.sdk import dag, get_current_context, task

from wattflow.orchestration import delivery_window, run_step


@dag(
    dag_id="wattflow_daily",
    schedule="0 6 * * *",
    start_date=datetime(2024, 1, 1, tzinfo=UTC),
    catchup=False,
    # dbt replaces shared reporting tables. Queue manual and daily runs behind each other.
    max_active_runs=1,
    default_args={"execution_timeout": timedelta(minutes=35)},
    tags=["wattflow", "energy"],
)
def wattflow_daily():
    @task(multiple_outputs=False, retries=0)
    def resolve_window():
        # Use the original run timestamp, not the wall clock on a delayed retry.
        run = get_current_context()["dag_run"]
        return delivery_window(run.run_after, run.conf or {})

    @task(retries=2, retry_delay=timedelta(minutes=5), retry_exponential_backoff=True)
    def ingest(window):
        # The loader already retries short HTTP failures and commits both sources atomically.
        run_step("ingest", window)

    @task(retries=0)
    def check_raw(window):
        # Data errors require correction. Do not retry them as transient network failures.
        run_step("check_raw", window)

    @task(retries=0)
    def build(window):
        # Keep the default all-success trigger so failed upstream tasks block publication.
        run_step("build", window)

    window = resolve_window()
    ingest(window) >> check_raw(window) >> build(window)


wattflow_dag = wattflow_daily()
