import os
from pathlib import Path

from flask import Flask, flash as flask_flash, jsonify, redirect, render_template, request, url_for
from dotenv import load_dotenv
from sqlalchemy.engine import make_url
from flask_wtf.csrf import CSRFError

from .extensions import csrf, db, login_manager, migrate
from .i18n import get_language, language_bp, translate


def database_url(testing=False):
    env_file = Path(__file__).resolve().parents[1] / ".env"
    if env_file.is_file():
        load_dotenv(env_file)
    elif os.name == "nt" and not os.getenv("DATABASE_URL"):
        load_dotenv(Path(os.environ["LOCALAPPDATA"]) / "YurtTakip/pg18/local.env")
    key = "TEST_DATABASE_URL" if testing else "DATABASE_URL"
    value = os.getenv(key)
    if not value:
        raise ValueError(f"{key} must specify a PostgreSQL database")
    url = make_url(value)
    if url.drivername not in {"postgres", "postgresql", "postgresql+psycopg"} or not url.database:
        raise ValueError("Only PostgreSQL is supported")
    if testing and (not url.database.endswith("_test") or url.database == database_url().database):
        raise ValueError("Use a separate PostgreSQL database ending in _test")
    return url.set(drivername="postgresql+psycopg")


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    config = dict(test_config or {})
    if "SQLALCHEMY_DATABASE_URI" in config:
        raise ValueError("Configure PostgreSQL through DATABASE_URL or TEST_DATABASE_URL")
    url = database_url(config.get("TESTING", False))
    app.config.from_mapping(
        SECRET_KEY=os.getenv("SECRET_KEY", "local-development-key-change-before-deploying"),
        SQLALCHEMY_DATABASE_URI=url,
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        MAX_CONTENT_LENGTH=5 * 1024 * 1024,
        MAX_PHOTO_BYTES=5 * 1024 * 1024,
        UPLOAD_FOLDER=str(Path(app.instance_path) / "uploads"),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
    )
    render = os.getenv("RENDER") == "true" and not config.get("TESTING")
    if render:
        from .deployment import configure_render, register_schema
        configure_render(app, url)
    app.config.update(config)
    Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    Path(app.config["UPLOAD_FOLDER"]).mkdir(parents=True, exist_ok=True)
    db.init_app(app)
    if render:
        register_schema(app)

    @app.get("/healthz")
    def health():
        return jsonify(status="ok")

    migrate.init_app(app, db)
    login_manager.init_app(app)

    @app.before_request
    def allow_photo_form_overhead():
        # Reserve space for multipart headers, text fields and CSRF before parsing.
        if request.endpoint == "issues.create_issue" and request.method == "POST":
            request.max_content_length = app.config["MAX_PHOTO_BYTES"] + 64 * 1024

    csrf.init_app(app)
    login_manager.login_view = "auth.login"
    login_manager.login_message = None

    @login_manager.unauthorized_handler
    def unauthorized():
        if request.blueprint == "api":
            return jsonify(error=translate("Giriş yapmanız gerekiyor.")), 401
        flask_flash(translate("Bu sayfaya erişmek için giriş yapın."), "warning")
        return redirect(url_for("auth.login", next=request.url))

    from . import models  # noqa: F401
    from .api import api_bp
    from .auth import auth_bp
    from .issues import issues_bp
    from .main import main_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(main_bp)
    app.register_blueprint(issues_bp)
    app.register_blueprint(api_bp)
    app.register_blueprint(language_bp)

    @app.context_processor
    def inject_language():
        language = get_language()
        return {
            "t": translate,
            "current_language": language,
            "current_direction": "rtl" if language == "ar" else "ltr",
        }

    @app.errorhandler(404)
    def not_found(error):
        return render_template("errors/404.html"), 404

    @app.errorhandler(413)
    def too_large(error):
        if request.endpoint == "issues.create_issue":
            from flask_login import current_user
            if current_user.is_authenticated and current_user.role == "student":
                # The body may not be readable when the request itself exceeds the cap.
                return render_template("issues/new.html", photo_error=True, fields={}), 413
        return render_template("errors/413.html"), 413

    @app.errorhandler(CSRFError)
    def csrf_error(error):
        message = translate("Güvenlik doğrulaması başarısız. Sayfayı yenileyip tekrar deneyin.")
        if request.blueprint == "api":
            return jsonify(error=message), 400
        return render_template("errors/400.html"), 400

    @app.cli.command("create-manager")
    def create_manager_command():
        """İlk yönetici hesabını etkileşimli olarak oluştur."""
        import getpass
        import click
        from .models import User

        name = click.prompt("Yönetici adı")
        email = click.prompt("Yönetici e-posta adresi").strip().lower()
        password = getpass.getpass("Şifre (en az 8 karakter): ")
        if len(password) < 8 or db.session.scalar(db.select(User.id).where(User.email == email)):
            raise click.ClickException("Şifre çok kısa veya e-posta adresi zaten kayıtlı.")
        user = User(name=name.strip(), email=email, role="manager")
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        click.echo("Yönetici hesabı oluşturuldu.")

    return app
