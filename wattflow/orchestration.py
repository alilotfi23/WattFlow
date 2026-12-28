"""Airflow task logic kept independent of the scheduler and its dependencies."""

import json
import logging
import os
import subprocess
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Literal

log = logging.getLogger(__name__)
ROOT = Path(__file__).resolve().parents[1]
ERA5_DELAY = timedelta(days=7)


def delivery_window(run_after: datetime, conf: dict) -> dict[str, str]:
    """Resolve the same UTC window on retries, even when they cross midnight."""
    if run_after.utcoffset() is None:
        raise ValueError("Airflow must provide a timezone-aware run timestamp")

    # The latest complete day starts seven calendar days before the scheduled run.
    anchor = run_after.astimezone(UTC).date()
    latest = anchor - ERA5_DELAY
    if not conf:
        start = latest
        end = start + timedelta(days=1)
    else:
        if set(conf) != {"start", "end"}:
            raise ValueError(
                "Pass exactly start and end, or omit both for a daily load"
            )
        if not all(isinstance(value, str) for value in conf.values()):
            raise ValueError("Both dates must be ISO strings")
        start = date.fromisoformat(conf["start"])
        end = date.fromisoformat(conf["end"])
        if start.isoformat() != conf["start"] or end.isoformat() != conf["end"]:
            raise ValueError("Expected YYYY-MM-DD dates")
        if not 1 <= (end - start).days <= 7:
            raise ValueError("A backfill must cover one to seven UTC days")
        if end > latest + timedelta(days=1):
            raise ValueError("Backfill enters the seven-day ERA5 publication buffer")

    # Only dates cross the XCom boundary. Credentials stay in the worker environment.
    return {"start": start.isoformat(), "end": end.isoformat()}


def run_step(
    step: Literal["ingest", "check_raw", "build"], window: dict[str, str]
) -> None:
    """Execute a pipeline command in the worker's separate data environment."""
    # Do not import dbt or the PostgreSQL driver into the Airflow scheduler.
    bin_dir = Path(os.environ["WATTFLOW_BIN"])
    if not bin_dir.is_absolute():
        raise ValueError("WATTFLOW_BIN must be an absolute path")
    start, end = window["start"], window["end"]
    if step == "ingest":
        command = [
            str(bin_dir / "python"),
            "-m",
            "wattflow.ingest",
            "--start",
            start,
            "--end",
            end,
        ]
    elif step in {"check_raw", "build"}:
        # Validate raw observations before replacing any reporting tables.
        action = (
            ["test", "--select", "source:wattflow_raw"]
            if step == "check_raw"
            else ["build"]
        )
        variables = json.dumps({"quality_start": start, "quality_end": end})
        command = [
            str(bin_dir / "dbt"),
            *action,
            "--project-dir",
            "dbt",
            "--profiles-dir",
            "dbt",
            "--vars",
            variables,
        ]
    else:
        raise ValueError(f"Unknown step: {step}")

    log.info("step=%s start=%s end_exclusive=%s", step, start, end)
    # Pass an argument vector directly. A nonzero exit must fail the Airflow task.
    subprocess.run(command, cwd=ROOT, check=True, timeout=1800)
