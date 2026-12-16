"""Start the project-local Windows PostgreSQL server and Flask development app."""
import os
import subprocess
from pathlib import Path


def main():
    root = Path(os.environ["LOCALAPPDATA"]) / "YurtTakip" / "pg18"
    if not (root / "local.env").is_file() or os.getenv("DATABASE_URL") or Path(__file__).with_name(".env").exists():
        raise SystemExit("For custom database settings use flask --app run run")
    pg_ctl = root / "pgsql" / "bin" / "pg_ctl.exe"
    data = root / "data"
    ready = pg_ctl.with_name("pg_isready.exe")
    status = subprocess.run([ready, "-q", "-h", "127.0.0.1", "-p", "55432", "-U", "yurttakip", "-d", "dorm_maintenance"])
    if status.returncode == 2:
        subprocess.run([pg_ctl, "start", "-D", data, "-w", "-l", root / "postgres.log"], check=True)
    elif status.returncode:
        raise SystemExit("PostgreSQL is not ready. Check postgres.log.")
    from app import create_app
    create_app().run(host="127.0.0.1")


if __name__ == "__main__":
    main()
