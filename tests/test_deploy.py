import unittest
import os
from unittest.mock import patch
from app import create_app


class DeploymentTests(unittest.TestCase):
    @patch.dict(os.environ, {"RENDER": "true", "SECRET_KEY": ""})
    def test_missing_secret_stops_startup(self):
        with self.assertRaises(ValueError):
            create_app()

    @patch.dict(os.environ, {
        "RENDER": "true", "SECRET_KEY": "x"*48,
        "DATABASE_URL": "postgresql://postgres.demo:test@aws-0-eu.pooler.supabase.com:5432/postgres",
        "SUPABASE_SECRET_KEY": "sb_secret_test"
    })
    def test_render_settings(self):
        app = create_app()
        self.assertTrue(app.config["SESSION_COOKIE_SECURE"])
        self.assertEqual(app.config["STORAGE_HOST"], "demo.supabase.co")
        self.assertEqual(app.config["SQLALCHEMY_DATABASE_URI"].query["sslmode"], "require")
        self.assertEqual(app.test_client().get("/healthz").status_code, 200)

    @patch("app.storage._request")
    def test_private_bucket_setup(self, request):
        from app.storage import ensure_bucket, StorageError
        request.return_value = b"[]"
        ensure_bucket()
        self.assertEqual(request.call_args.args[:2], ("POST", "bucket"))
        self.assertIn(b'"public": false', request.call_args.args[2])
        request.return_value = b'[{"id":"issue-photos","public":true}]'
        with self.assertRaises(StorageError):
            ensure_bucket()

    @patch.dict(os.environ, {"MANAGER_EMAIL":"demo@example.test", "MANAGER_PASSWORD":"only-for-testing"})
    def test_migrations_and_first_manager(self):
        from flask_migrate import upgrade
        from app import db
        from app.models import User
        from app.deployment import register_schema, bootstrap_manager

        app = create_app({"TESTING": True})
        register_schema(app)
        with app.app_context():
            with db.engine.begin() as con:
                con.exec_driver_sql("CREATE SCHEMA yurttakip")
            try:
                upgrade(revision="ea623d82ceaa")
                with db.engine.begin() as con:
                    con.exec_driver_sql(
                        "INSERT INTO users (name, email, role, password_hash, created_at) "
                        "VALUES ('Ada', 'ada@example.test', 'student', '!', NOW())"
                    )
                upgrade()
                existing = User.query.one()
                self.assertTrue(existing.is_active)
                self.assertFalse(existing.must_change_password)
                self.assertEqual(existing.session_version, 0)
                self.assertEqual(existing.email, "ada@example.test")
                self.assertEqual(existing.password_hash, "!")
                bootstrap_manager()
                bootstrap_manager()
                self.assertEqual(db.session.scalar(db.text("select current_schema()")), "yurttakip")
                self.assertTrue(User.query.filter_by(role="manager").one().check_password("only-for-testing"))
            finally:
                db.session.remove()
                with db.engine.begin() as con:
                    con.exec_driver_sql("DROP SCHEMA yurttakip CASCADE")
                db.engine.dispose()
