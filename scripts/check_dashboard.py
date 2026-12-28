"""Check the running Grafana instance, including PostgreSQL access and time macros."""

import base64
import json
import os
from datetime import datetime
from pathlib import Path
from urllib.request import Request, urlopen


def grafana(path: str, password: str, body: dict | None = None) -> dict:
    token = base64.b64encode(f"admin:{password}".encode()).decode()
    request = Request(
        f"http://127.0.0.1:3000/api/{path}",
        data=json.dumps(body).encode() if body else None,
        headers={"Authorization": f"Basic {token}", "Content-Type": "application/json"},
    )
    with urlopen(request, timeout=30) as response:
        return json.load(response)


def main() -> None:
    password = os.getenv("GRAFANA_PASSWORD")
    if not password:
        # Only read the generated local credential, without sourcing arbitrary shell code.
        env = Path(__file__).resolve().parents[1] / ".env"
        password = next(
            line.partition("=")[2]
            for line in env.read_text().splitlines()
            if line.startswith("GRAFANA_PASSWORD=")
        )
    dashboard = grafana("dashboards/uid/wattflow", password)["dashboard"]
    if len(dashboard["panels"]) != 7:
        raise RuntimeError("Expected seven provisioned panels")
    times = {
        key: str(int(datetime.fromisoformat(value).timestamp() * 1000))
        for key, value in dashboard["time"].items()
    }
    for panel in dashboard["panels"]:
        # Ask Grafana to expand the actual dashboard SQL using its read-only data source.
        result = grafana("ds/query", password, {**times, "queries": panel["targets"]})
        frames = result["results"]["A"]["frames"]
        expected = 1 if panel["type"] == "stat" else 168
        if not frames:
            raise RuntimeError(f"No data for {panel['title']}")
        for frame in frames:
            values = frame["data"]["values"]
            if not values or any(len(col) != expected or None in col for col in values):
                raise RuntimeError(f"Incomplete data for {panel['title']}")
        print(f"{panel['title']}: {expected} rows")


if __name__ == "__main__":
    main()
