"""Django settings for the storefront and its staff dashboard."""
import dj_database_url
from decouple import Csv, config
from django.core.exceptions import ImproperlyConfigured

from ecomm.static_settings import BASE_DIR, STATIC_ROOT, STATIC_URL, STATICFILES_DIRS, STORAGES

TEMPLATE_DIR = BASE_DIR / "templates"

SECRET_KEY = config("SECRET_KEY", default="")
if not SECRET_KEY.strip():
    raise ImproperlyConfigured("Set SECRET_KEY in the web service variables, or in .env for local development.")
DEBUG = config("DEBUG", default=False, cast=bool)
STORE_PREVIEW = DEBUG and config("STORE_PREVIEW", default=False, cast=bool)
RAILWAY_DOMAIN = config("RAILWAY_PUBLIC_DOMAIN", default="").strip()
RAILWAY_ENVIRONMENT_ID = config("RAILWAY_ENVIRONMENT_ID", default="").strip()
if DEBUG and RAILWAY_ENVIRONMENT_ID:
    raise ImproperlyConfigured("Disable DEBUG before deploying to Railway.")

ALLOWED_HOSTS = config("ALLOWED_HOSTS", default="localhost,127.0.0.1" if DEBUG else "", cast=Csv())
if RAILWAY_DOMAIN:
    ALLOWED_HOSTS.append(RAILWAY_DOMAIN)
if not DEBUG:
    if len(SECRET_KEY) < 50 or len(set(SECRET_KEY)) < 5 or SECRET_KEY.startswith("django-insecure-"):
        raise ImproperlyConfigured("Use a fresh, random production SECRET_KEY of at least 50 characters.")
    if not ALLOWED_HOSTS or any(not host or "*" in host or host.startswith(".") or "/" in host
                                for host in ALLOWED_HOSTS):
        raise ImproperlyConfigured("Provide exact ALLOWED_HOSTS or a Railway public domain.")
    on_railway = bool(RAILWAY_ENVIRONMENT_ID or RAILWAY_DOMAIN)
    if on_railway:
        ALLOWED_HOSTS.append("healthcheck.railway.app")

    # Railway terminates TLS and sets X-Forwarded-Proto on the internal request.
    # Other hosts must explicitly opt in behind a trusted proxy.
    if config("TRUST_PROXY_HTTPS", default=on_railway, cast=bool):
        SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SECURE_SSL_REDIRECT = True
    SECURE_REDIRECT_EXEMPT = [r"^healthz/$"]
    SECURE_HSTS_SECONDS = config("HSTS_SECONDS", default=3600, cast=int)
    SECURE_HSTS_INCLUDE_SUBDOMAINS = config("HSTS_INCLUDE_SUBDOMAINS", default=False, cast=bool)
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    CSRF_COOKIE_SAMESITE = "Lax"
    SECURE_CONTENT_TYPE_NOSNIFF = True
    SECURE_REFERRER_POLICY = "same-origin"
    X_FRAME_OPTIONS = "DENY"

    # Railway collects stderr. Keep detailed error pages disabled for visitors.
    LOGGING = {
        "version": 1,
        "disable_existing_loggers": False,
        "formatters": {"request_error": {"()": "ecomm.diagnostics.RequestErrorFormatter"}},
        "handlers": {
            "stderr": {"class": "logging.StreamHandler", "formatter": "request_error", "level": "ERROR"},
        },
        "loggers": {
            "django.request": {"handlers": ["stderr"], "level": "ERROR", "propagate": False},
        },
    }

# Same-origin admin requests pass the built-in Django CSRF checks automatically.
CSRF_TRUSTED_ORIGINS = config("CSRF_TRUSTED_ORIGINS", default="", cast=Csv())
if not DEBUG and any(not origin.startswith("https://") or "*" in origin for origin in CSRF_TRUSTED_ORIGINS):
    raise ImproperlyConfigured("CSRF_TRUSTED_ORIGINS must contain explicit HTTPS origins.")
BASE_URL = config("BASE_URL", default="http://127.0.0.1:8000" if DEBUG else f"https://{ALLOWED_HOSTS[0]}")


INSTALLED_APPS = [
    'ecomm.admin_config.StoreAdminConfig',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django.contrib.humanize',

    # Apps
    'products',
    'accounts',
    'home',

    # for crispy forms
    'django_countries',
    'crispy_forms',
    'crispy_bootstrap4',
]

CRISPY_TEMPLATE_PACK = 'bootstrap4'

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'ecomm.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [TEMPLATE_DIR],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'django.template.context_processors.request',
                'home.context_processors.storefront',
            ],
        },
    },
]

WSGI_APPLICATION = 'ecomm.wsgi.application'


# A missing connection string must never create a throwaway production database.
database_url = config("DATABASE_URL", default="")
if database_url:
    if not database_url.startswith(("postgres://", "postgresql://")):
        raise ImproperlyConfigured("DATABASE_URL must point to PostgreSQL.")
    database = dj_database_url.parse(database_url, conn_max_age=60, conn_health_checks=True)
    if not database["NAME"]:
        raise ImproperlyConfigured("Include the PostgreSQL database name in DATABASE_URL.")
    options = database.setdefault("OPTIONS", {})
    options.setdefault("connect_timeout", 10)
    if not DEBUG:
        if options.setdefault("sslmode", "require") not in {"require", "verify-ca", "verify-full"}:
            raise ImproperlyConfigured("Use TLS for the production PostgreSQL connection.")
    DATABASES = {"default": database}
elif DEBUG:
    DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": BASE_DIR / "db.sqlite3"}}
else:
    raise ImproperlyConfigured("DATABASE_URL is required when DEBUG=False.")


# Password validation
# https://docs.djangoproject.com/en/5.0/ref/settings/#auth-password-validators

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]


# Internationalization
# https://docs.djangoproject.com/en/5.0/topics/i18n/

LANGUAGE_CODE = 'en-us'

TIME_ZONE = 'UTC'

USE_I18N = True

USE_TZ = True


MEDIA_ROOT = BASE_DIR / ("public/media" if DEBUG else "uploads")
MEDIA_URL = "/media/"


STORE_NAME = config('STORE_NAME', default='Sardar Ji Supplement Wale')
STORE_LOGO_STATIC_PATH = config(
    'STORE_LOGO_STATIC_PATH',
    default='images/sardar-ji-supplement-wale-logo.webp',
)
STORE_WHATSAPP_NUMBER = config('STORE_WHATSAPP_NUMBER', default='')
STORE_INSTAGRAM_URL = config('STORE_INSTAGRAM_URL', default='')
STORE_LOCATION = config('STORE_LOCATION', default='')
STORE_CITY = config('STORE_CITY', default='Kanpur')
STORE_CONTACT_NUMBER = config('STORE_CONTACT_NUMBER', default='')
STORE_MAP_URL = config('STORE_MAP_URL', default='')

# Default primary key field type
# https://docs.djangoproject.com/en/5.0/ref/settings/#default-auto-field


DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# Mail Configuration
EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
EMAIL_HOST = 'smtp.gmail.com'
EMAIL_PORT = 587
EMAIL_USE_TLS = True
EMAIL_HOST_USER = config('EMAIL_HOST_USER', default='')
EMAIL_HOST_PASSWORD = config('EMAIL_HOST_PASSWORD', default='')
DEFAULT_FROM_EMAIL = EMAIL_HOST_USER
EMAIL_USE_SSL = False

# RazorPay API KEYS
RAZORPAY_KEY_ID = config('RAZORPAY_KEY_ID', default='')
RAZORPAY_SECRET_KEY = config('RAZORPAY_SECRET_KEY', default='')

DEFAULT_DOMAIN = '127.0.0.1:8000'
DEFAULT_HTTP_PROTOCOL = 'http'
