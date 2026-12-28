"""Check scheduling decisions without needing a running scheduler or live APIs."""

import json
import subprocess
from datetime import UTC, datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from wattflow.orchestration import delivery_window, run_step

RUN = datetime(2025, 1, 8, 6, tzinfo=UTC)
WEEK = {"start": "2024-10-24", "end": "2024-10-31"}


def test_daily_window_uses_utc_and_original_run_time():
    # A worker west of UTC sees the previous calendar date at this instant.
    local = RUN.astimezone(timezone(timedelta(hours=-8)))
    expected = {"start": "2025-01-01", "end": "2025-01-02"}
    assert delivery_window(RUN, {}) == delivery_window(local, {}) == expected
    assert delivery_window(RUN, WEEK) == WEEK


@pytest.mark.parametrize(
    "conf",
    [
        {"start": "2024-06-15"},
        {"start": "2024-01-01", "end": "2024-01-09"},
        {"start": "2024-01-01", "end": "2024-01-01"},
        {"start": "2024-01-01", "end": "2023-12-31"},
        {"start": "2025-01-02", "end": "2025-01-03"},
        {"start": "2024-02-30", "end": "2024-03-01"},
        {"start": None, "end": "2024-03-01"},
        {**WEEK, "arbitrary": "extra"},
    ],
)
def test_bad_backfills_fail_before_fetch(conf):
    with pytest.raises(ValueError):
        delivery_window(RUN, conf)


def test_same_window_reaches_all_commands(monkeypatch, tmp_path):
    monkeypatch.setenv("WATTFLOW_BIN", str(tmp_path))
    execute = Mock()
    monkeypatch.setattr(subprocess, "run", execute)
    for step in ("ingest", "check_raw", "build"):
        run_step(step, WEEK)
    ingest, check, build = execute.call_args_list
    assert ingest.args[0][-4:] == ["--start", WEEK["start"], "--end", WEEK["end"]]
    assert check.args[0][1:4] == ["test", "--select", "source:wattflow_raw"]
    assert build.args[0][1] == "build"
    for call in (check, build):
        assert json.loads(call.args[0][-1]) == {
            "quality_start": WEEK["start"],
            "quality_end": WEEK["end"],
        }
        assert call.kwargs["check"] is True

    # A failed quality command must propagate to the Airflow worker.
    execute.side_effect = subprocess.CalledProcessError(1, ["dbt", "test"])
    with pytest.raises(subprocess.CalledProcessError):
        run_step("check_raw", WEEK)


def test_airflow_graph_and_task_functions(monkeypatch):
    # The graph test runs in the SDK environment. Data-only installs can run all other tests.
    pytest.importorskip("airflow.sdk")
    from dags import wattflow_daily as module

    dag = module.wattflow_dag
    assert dag.schedule == "0 6 * * *"
    assert dag.max_active_runs == 1 and not dag.catchup
    assert set(dag.task_ids) == {"resolve_window", "ingest", "check_raw", "build"}
    assert dag.get_task("ingest").retries == 2
    assert dag.get_task("ingest").retry_exponential_backoff
    assert dag.get_task("check_raw").retries == 0
    assert dag.get_task("build").trigger_rule == "all_success"
    assert dag.get_task("build").upstream_task_ids == {"resolve_window", "check_raw"}
    assert dag.get_task("check_raw").upstream_task_ids == {"resolve_window", "ingest"}
    assert dag.get_task("ingest").upstream_task_ids == {"resolve_window"}

    run = SimpleNamespace(run_after=RUN, conf=WEEK)
    monkeypatch.setattr(module, "get_current_context", lambda: {"dag_run": run})
    execute = Mock()
    monkeypatch.setattr(module, "run_step", execute)
    window = dag.get_task("resolve_window").python_callable()
    assert window == WEEK
    for name in ("ingest", "check_raw", "build"):
        dag.get_task(name).python_callable(window)
        execute.assert_called_with(name, WEEK)
