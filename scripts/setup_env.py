"""Generate local, URL-safe service credentials once, without printing them."""

from pathlib import Path
from secrets import token_hex


def main() -> None:
    path = Path(__file__).resolve().parents[1] / ".env"
    names = (
        "POSTGRES_PASSWORD",
        "WATTFLOW_PASSWORD",
        "READER_PASSWORD",
        "GRAFANA_PASSWORD",
    )
    # Exclusive creation protects credentials already bound to persistent volumes.
    try:
        with path.open("x", encoding="utf-8") as stream:
            path.chmod(0o600)
            for name in names:
                stream.write(f"{name}={token_hex(24)}\n")
    except FileExistsError:
        print("Keeping the existing .env file.")
    else:
        print("Created .env. Keep it private and retain it with the database volumes.")


if __name__ == "__main__":
    main()
