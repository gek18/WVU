"""Render configuration and first-deploy setup."""
import os
import re

from sqlalchemy import event
from werkzeug.middleware.proxy_fix import ProxyFix

from .extensions import db


def configure_render(app, url):
    secret = os.environ.get("SECRET_KEY", "")
    key = os.environ.get("SUPABASE_SECRET_KEY", "")
    project = re.fullmatch(r"postgres\.([a-z0-9]+)", url.username or "")
    if len(secret) < 32 or not key.startswith("sb_secret_"):
        raise ValueError("Set SECRET_KEY and SUPABASE_SECRET_KEY in Render")
    if not project or not (url.host or "").endswith(".pooler.supabase.com") or url.port != 5432:
        raise ValueError("Use the Supabase Session pooler URI on port 5432")
    app.config.update(
        STORAGE_HOST=f"{project[1]}.supabase.co", SUPABASE_SECRET_KEY=key,
        SQLALCHEMY_DATABASE_URI=url.update_query_dict({"sslmode": "require"}),
        SQLALCHEMY_ENGINE_OPTIONS={"pool_pre_ping": True, "pool_size": 4, "max_overflow": 1,
                                   "pool_recycle": 300, "hide_parameters": True},
        SESSION_COOKIE_SECURE=True, REMEMBER_COOKIE_SECURE=True,
    )
    app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1)


def use_private_schema(connection, _record):
    # Supabase exposes public through its Data API. Keep all Flask tables separate.
    with connection.cursor() as cursor:
        cursor.execute("SET search_path TO yurttakip")
    connection.commit()


def register_schema(app):
    with app.app_context():
        event.listen(db.engine, "connect", use_private_schema, insert=True)


def bootstrap_manager():
    from .models import User

    if db.session.scalar(db.select(User.id).where(User.role == "manager").limit(1)):
        return
    email = os.getenv("MANAGER_EMAIL", "").strip().lower()
    password = os.getenv("MANAGER_PASSWORD", "")
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email) or len(email) > 255 or not 12 <= len(password) <= 128:
        raise ValueError("Set MANAGER_EMAIL and a 12-128 character MANAGER_PASSWORD")
    user = User(name="YurtTakip", email=email, role="manager")
    user.set_password(password)
    db.session.add(user)
    db.session.commit()
