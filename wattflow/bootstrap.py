"""Populate the dashboard's reference week using the same commands as the DAG."""

from .orchestration import run_step


def main() -> None:
    # Fixed UTC dates keep the first view reproducible even after the clock changes.
    window = {"start": "2024-06-10", "end": "2024-06-17"}
    for step in ("ingest", "check_raw", "build"):
        run_step(step, window)


if __name__ == "__main__":
    main()
