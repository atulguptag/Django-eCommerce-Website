import io
import os
import runpy
import shlex
import subprocess
import sys
import tomllib
from tempfile import TemporaryDirectory
from unittest.mock import patch

from decouple import Config, RepositoryEmpty
from django.conf import settings
from django.core.exceptions import ImproperlyConfigured, ValidationError
from django.core.files.storage import default_storage
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import DatabaseError, OperationalError, ProgrammingError
from django.http import Http404
from django.test import RequestFactory, TestCase, override_settings
from PIL import Image

from ecomm.diagnostics import RequestErrorFormatter
from ecomm.views import catalogue_photo
from products.admin import CataloguePhotoField


class ProductionSettingsTests(TestCase):
    def test_railway_collectstatic_without_runtime_credentials(self):
        config = tomllib.loads((settings.BASE_DIR / "railway.toml").read_text())
        command = shlex.split(config["build"]["buildCommand"])
        self.assertEqual(command[:3], ["python", "manage.py", "collectstatic"])
        result = subprocess.run(
            [sys.executable, *command[1:], "--dry-run"],
            cwd=settings.BASE_DIR,
            # Blank values also override any developer credentials in .env.
            env={"SECRET_KEY": "", "DATABASE_URL": "", "RAILWAY_ENVIRONMENT_ID": "test"},
            capture_output=True,
            text=True,
            timeout=30,
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def load_settings(self, **overrides):
        env = {
            "SECRET_KEY": "only-for-django-settings-tests-" * 3,
            "RAILWAY_PUBLIC_DOMAIN": "test-shop.up.railway.app",
            "RAILWAY_ENVIRONMENT_ID": "test",
            "STORE_PREVIEW": "True",
            "DATABASE_URL": "postgresql://owner@example.invalid/shop",
            **overrides,
        }
        # Isolate settings from both the developer's environment and their .env.
        with patch.dict(os.environ, env, clear=True), patch("decouple.config", Config(RepositoryEmpty())):
            return runpy.run_path(str(settings.BASE_DIR / "ecomm/settings.py"))

    def test_railway_defaults(self):
        config = self.load_settings()
        self.assertFalse(config["DEBUG"])
        self.assertFalse(config["STORE_PREVIEW"])
        self.assertEqual(config["ALLOWED_HOSTS"], ["test-shop.up.railway.app", "healthcheck.railway.app"])
        database = config["DATABASES"]["default"]
        self.assertEqual(database["ENGINE"], "django.db.backends.postgresql")
        self.assertEqual(database["OPTIONS"]["sslmode"], "require")
        for setting in ("SECURE_SSL_REDIRECT", "SESSION_COOKIE_SECURE", "CSRF_COOKIE_SECURE"):
            self.assertTrue(config[setting])
        self.assertEqual(config["SECURE_PROXY_SSL_HEADER"], ("HTTP_X_FORWARDED_PROTO", "https"))
        self.assertNotIn("SECURE_PROXY_SSL_HEADER", self.load_settings(TRUST_PROXY_HTTPS="False"))

    def test_railway_https_reaches_store_instead_of_redirecting_to_itself(self):
        config = self.load_settings()
        host = config["RAILWAY_DOMAIN"]
        with self.settings(
            ALLOWED_HOSTS=config["ALLOWED_HOSTS"],
            SECURE_PROXY_SSL_HEADER=config.get("SECURE_PROXY_SSL_HEADER"),
            SECURE_SSL_REDIRECT=config["SECURE_SSL_REDIRECT"],
            SECURE_REDIRECT_EXEMPT=config["SECURE_REDIRECT_EXEMPT"],
        ):
            for path in ("/", "/admin/login/"):
                with self.subTest(path=path):
                    response = self.client.get(path, HTTP_HOST=host, HTTP_X_FORWARDED_PROTO="https")
                    self.assertEqual(response.status_code, 200)
            redirect = self.client.get("/", HTTP_HOST=host)
            self.assertRedirects(redirect, f"https://{host}/", status_code=301, fetch_redirect_response=False)
            self.assertEqual(self.client.get("/healthz/", HTTP_HOST="healthcheck.railway.app").status_code, 200)

    def test_non_railway_proxy_trust_requires_opt_in(self):
        env = dict(RAILWAY_ENVIRONMENT_ID="", RAILWAY_PUBLIC_DOMAIN="", ALLOWED_HOSTS="store.example.org")
        self.assertNotIn("SECURE_PROXY_SSL_HEADER", self.load_settings(**env))
        self.assertIn("SECURE_PROXY_SSL_HEADER", self.load_settings(**env, TRUST_PROXY_HTTPS="True"))

    def test_rejects_unsafe_deployment(self):
        for field, value in (
            ("DATABASE_URL", ""),
            ("DATABASE_URL", "sqlite:///db.sqlite3"),
            ("DATABASE_URL", "postgres://db.example/shop?sslmode=disable"),
            ("RAILWAY_PUBLIC_DOMAIN", ""),
            ("ALLOWED_HOSTS", "*"),
            ("CSRF_TRUSTED_ORIGINS", "https://*.example.org"),
            ("SECRET_KEY", ""),
            ("SECRET_KEY", "replace-me"),
            ("DEBUG", "True"),
        ):
            with self.subTest(field=field, value=value), self.assertRaises(ImproperlyConfigured):
                self.load_settings(**{field: value})


class DeploymentTests(TestCase):
    def test_private_database_log_identifies_request_without_leaking_details(self):
        error = OperationalError("connection refused: postgresql://owner:secret-marker@db/shop")
        with self.assertLogs("django.request", level="ERROR") as logs, patch(
            "ecomm.views.Product.objects.exists", side_effect=error
        ):
            response = self.client.get("/healthz/?key=query-marker", HTTP_X_RAILWAY_REQUEST_ID="sample-123")
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.content, b"")
        self.assertEqual(len(logs.records), 1)
        line = RequestErrorFormatter().format(logs.records[0])
        self.assertIn("request_id=sample-123 status=503 route=/healthz/", line)
        self.assertIn("error=OperationalError reason=connection-refused", line)
        self.assertNotIn("secret-marker", line)
        self.assertNotIn("query-marker", line)

    def test_homepage_log_includes_sqlstate_without_database_message(self):
        error = ProgrammingError("private SQL")
        error.__cause__ = Exception("private driver details")
        error.__cause__.sqlstate = "42P01"
        self.client.raise_request_exception = False
        with self.assertLogs("django.request", level="ERROR") as logs, patch(
            "home.views.Catalogue", side_effect=error
        ):
            response = self.client.get("/")
        self.assertEqual(response.status_code, 500)
        line = RequestErrorFormatter().format(logs.records[0])
        self.assertIn("status=500 route=/ error=ProgrammingError sqlstate=42P01", line)
        self.assertNotIn("private SQL", line)
        self.assertNotIn("private driver details", line)
        self.assertNotIn(b"private SQL", response.content)

    def test_healthcheck_probes_database(self):
        self.assertContains(self.client.get("/healthz/"), "ok")
        with patch("ecomm.views.Product.objects.exists", side_effect=DatabaseError("private details")):
            self.assertNotContains(self.client.get("/healthz/"), "private details", status_code=503)

    def test_only_catalogue_photos_are_served(self):
        request = RequestFactory().get("/")
        with TemporaryDirectory() as folder, override_settings(MEDIA_ROOT=folder):
            photo = io.BytesIO()
            Image.new("RGB", (12, 12)).save(photo, format="PNG")
            field = CataloguePhotoField()
            with self.assertRaises(ValidationError):
                field.clean(SimpleUploadedFile("bad.jpg", photo.getvalue()))
            upload = field.clean(SimpleUploadedFile("pack.png", photo.getvalue()))
            default_storage.save("products/pack.png", upload)
            response = catalogue_photo(request, "products", "pack.png")
            self.addCleanup(response.close)
            self.assertEqual(response["Content-Type"], "image/png")
            self.assertEqual(b"".join(response.streaming_content), photo.getvalue())
            for scope, name in (("profile", "pack.png"), ("products", "bad.svg"), ("brands", "missing.jpg")):
                with self.assertRaises(Http404):
                    catalogue_photo(request, scope, name)
