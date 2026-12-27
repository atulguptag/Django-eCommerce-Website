"""Static asset build only. No project secrets, database or local .env required."""
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

# Include Django's admin assets without loading the shop's admin or database.
INSTALLED_APPS = [
    "django.contrib.staticfiles",
    "django.contrib.admin.apps.SimpleAdminConfig",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django_countries",
]

# The running app imports these same locations and storage backends.
STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
# Only the bundled font library is static. Never collect uploaded files.
STATICFILES_DIRS = [BASE_DIR / "static", ("fonts/fontawesome", BASE_DIR / "public/media/fonts/fontawesome")]
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedStaticFilesStorage"},
}
