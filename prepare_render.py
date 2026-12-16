"""Run once per Render start, before Gunicorn workers are launched."""
import psycopg
from flask_migrate import upgrade

from app import create_app, db
from app.deployment import bootstrap_manager
from app.storage import ensure_bucket


def main():
    app = create_app()
    if not app.config.get("STORAGE_HOST"):
        raise RuntimeError("This entry point is for Render only")
    with app.app_context():
        url = db.engine.url
        with psycopg.connect(host=url.host, port=url.port, user=url.username,
                             password=url.password, dbname=url.database, sslmode="require",
                             connect_timeout=15) as connection:
            connection.execute("CREATE SCHEMA IF NOT EXISTS yurttakip")
        ensure_bucket()
        upgrade()
        bootstrap_manager()


if __name__ == "__main__":
    main()
