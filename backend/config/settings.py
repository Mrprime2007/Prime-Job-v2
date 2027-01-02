"""Configuration Django principale de Prime Job."""

import os
import sys
from datetime import timedelta
from pathlib import Path
from urllib.parse import parse_qsl, unquote, urlparse

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR.parent / ".env")

SECRET_KEY = os.getenv(
    "DJANGO_SECRET_KEY",
    "dev-only-insecure-primejob-v2-secret-key-replace-in-prod",
)
DEBUG = os.getenv("DJANGO_DEBUG", "True").lower() in ("true", "1", "yes")
ALLOWED_HOSTS = [
    h.strip()
    for h in os.getenv(
        "DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1,backend,.onrender.com"
    ).split(",")
    if h.strip()
]

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # Tiers
    "corsheaders",
    "rest_framework",
    "rest_framework_simplejwt",
    "rest_framework_simplejwt.token_blacklist",
    "django_filters",
    "drf_spectacular",
    # Applications métier Prime Job V2
    "accounts",
    "opportunities",
    "applications",
    "services",
    "notifications",
    "messaging",
    "moderation",
    "ai_engine",
    "file_storage",
    "payments",
    "reviews",
    "crowd",
]

MIDDLEWARE = [
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

# Base de données : PostgreSQL par défaut, SQLite en fallback local/test
USE_SQLITE = (
    os.getenv("USE_SQLITE_FALLBACK", "False").lower() in ("true", "1", "yes")
    or "pytest" in sys.modules
    or "test" in sys.argv
)

if USE_SQLITE:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": os.getenv("POSTGRES_DB", "primejob_db"),
            "USER": os.getenv("POSTGRES_USER", "primejob_user"),
            "PASSWORD": os.getenv("POSTGRES_PASSWORD", "primejob_password"),
            "HOST": os.getenv("POSTGRES_HOST", "localhost"),
            "PORT": os.getenv("POSTGRES_PORT", "5432"),
        }
    }

    # Priorité à DATABASE_URL (Render, Heroku, etc.) si elle est fournie.
    DATABASE_URL = os.getenv("DATABASE_URL", "").strip()
    if DATABASE_URL:
        parsed = urlparse(DATABASE_URL)
        if parsed.scheme in ("postgres", "postgresql"):
            query = dict(parse_qsl(parsed.query))
            options = {}
            if query.get("sslmode"):
                options["sslmode"] = query["sslmode"]
            DATABASES["default"] = {
                "ENGINE": "django.db.backends.postgresql",
                "NAME": unquote(parsed.path.lstrip("/")) or "primejob_db",
                "USER": unquote(parsed.username or ""),
                "PASSWORD": unquote(parsed.password or ""),
                "HOST": parsed.hostname or "",
                "PORT": str(parsed.port or ""),
                "OPTIONS": options,
                "CONN_MAX_AGE": 600,
                "CONN_HEALTH_CHECKS": True,
            }

AUTH_USER_MODEL = "accounts.User"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 8}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "fr-fr"
TIME_ZONE = "Africa/Douala"
USE_I18N = True
USE_TZ = True

STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"

# En production, les fichiers média sont stockés en base pour survivre aux
# redéploiements des hébergeurs gratuits. En local, on garde le disque.
FILE_STORAGE_BACKEND = os.getenv(
    "FILE_STORAGE_BACKEND", "django.core.files.storage.FileSystemStorage"
)

STORAGES = {
    "default": {"BACKEND": FILE_STORAGE_BACKEND},
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedStaticFilesStorage",
    },
}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Limite d'upload sécurisée (5 Mo)
DATA_UPLOAD_MAX_MEMORY_SIZE = 5 * 1024 * 1024
FILE_UPLOAD_MAX_MEMORY_SIZE = 5 * 1024 * 1024

# CORS
CORS_ALLOWED_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ALLOWED_ORIGINS",
        "http://localhost:3000,http://127.0.0.1:3000",
    ).split(",")
    if origin.strip()
]
CORS_ALLOW_CREDENTIALS = True
# Autorise tous les domaines (utile pour les tunnels de préproduction).
# À laisser False en production : renseigner CORS_ALLOWED_ORIGINS à la place.
CORS_ALLOW_ALL_ORIGINS = os.getenv("CORS_ALLOW_ALL_ORIGINS", "False").lower() in (
    "true",
    "1",
    "yes",
)

CSRF_TRUSTED_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        "CSRF_TRUSTED_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000"
    ).split(",")
    if origin.strip()
]

# Derrière le proxy HTTPS de l'hébergeur (Render, Railway...)
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
USE_X_FORWARDED_HOST = True

SECURE_SSL_REDIRECT = os.getenv("SECURE_SSL_REDIRECT", "False" if DEBUG else "True").lower() in (
    "true",
    "1",
    "yes",
)
SESSION_COOKIE_SECURE = os.getenv("SESSION_COOKIE_SECURE", "False" if DEBUG else "True").lower() in (
    "true",
    "1",
    "yes",
)
CSRF_COOKIE_SECURE = os.getenv("CSRF_COOKIE_SECURE", "False" if DEBUG else "True").lower() in (
    "true",
    "1",
    "yes",
)
SECURE_HSTS_SECONDS = int(os.getenv("SECURE_HSTS_SECONDS", "0" if DEBUG else "31536000"))
SECURE_HSTS_INCLUDE_SUBDOMAINS = not DEBUG
SECURE_HSTS_PRELOAD = not DEBUG
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"
SECURE_REFERRER_POLICY = "same-origin"
SECURE_CROSS_ORIGIN_OPENER_POLICY = "same-origin"

# Django REST Framework
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ),
    "DEFAULT_PERMISSION_CLASSES": (
        "rest_framework.permissions.IsAuthenticatedOrReadOnly",
    ),
    "DEFAULT_FILTER_BACKENDS": (
        "django_filters.rest_framework.DjangoFilterBackend",
        "rest_framework.filters.SearchFilter",
        "rest_framework.filters.OrderingFilter",
    ),
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 12,
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "DEFAULT_THROTTLE_CLASSES": [
        "rest_framework.throttling.AnonRateThrottle",
        "rest_framework.throttling.UserRateThrottle",
    ],
    "DEFAULT_THROTTLE_RATES": {
        "anon": "120/minute",
        "user": "300/minute",
        "auth": "20/minute",
        "ai": "30/minute",
        "ai_public": "15/minute",
        "payments": "30/minute",
    },
}

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(hours=2),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=7),
    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": True,
    "AUTH_HEADER_TYPES": ("Bearer",),
}

SPECTACULAR_SETTINGS = {
    "TITLE": "Prime Job API",
    "DESCRIPTION": (
        "API RESTful de la plateforme Prime Job : emploi, stages, services "
        "professionnels, candidatures, supervision et modules d'intelligence artificielle."
    ),
    "VERSION": "2.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
}

# Celery / Redis
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
CELERY_BROKER_URL = REDIS_URL
CELERY_RESULT_BACKEND = REDIS_URL
CELERY_ACCEPT_CONTENT = ["json"]
CELERY_TASK_SERIALIZER = "json"
CELERY_RESULT_SERIALIZER = "json"
CELERY_TIMEZONE = TIME_ZONE
CELERY_TASK_ALWAYS_EAGER = os.getenv("CELERY_TASK_ALWAYS_EAGER", "False").lower() in ("true", "1")

# Email
# Si une adresse/mot de passe SMTP sont fournis (Gmail: smtp.gmail.com + mot de
# passe d'application), on active automatiquement le backend SMTP. Sinon, le
# backend console garde les développements et tests autonomes.
EMAIL_HOST_USER = os.getenv("EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = os.getenv("EMAIL_HOST_PASSWORD", "")
SMTP_CONFIGURED = bool(EMAIL_HOST_USER and EMAIL_HOST_PASSWORD)
EMAIL_BACKEND = os.getenv(
    "EMAIL_BACKEND",
    "django.core.mail.backends.smtp.EmailBackend" if SMTP_CONFIGURED else "django.core.mail.backends.console.EmailBackend",
)
# Sécurité : en production, ne jamais rester sur le backend console si SMTP est configuré.
if not DEBUG and SMTP_CONFIGURED and EMAIL_BACKEND.endswith("console.EmailBackend"):
    EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"

DEFAULT_FROM_EMAIL = os.getenv("DEFAULT_FROM_EMAIL") or EMAIL_HOST_USER or "noreply@primejob.cm"
EMAIL_HOST = os.getenv("EMAIL_HOST", "smtp.gmail.com" if SMTP_CONFIGURED else "")
EMAIL_PORT = int(os.getenv("EMAIL_PORT", "587"))
EMAIL_USE_TLS = os.getenv("EMAIL_USE_TLS", "True").lower() in ("true", "1", "yes")
EMAIL_TIMEOUT = int(os.getenv("EMAIL_TIMEOUT", "10"))
EMAIL_VERIFICATION_TTL_MINUTES = int(os.getenv("EMAIL_VERIFICATION_TTL_MINUTES", "10"))
EMAIL_FROM_NAME = os.getenv("EMAIL_FROM_NAME", "Prime Job")

# Délivrabilité Gmail : l'en-tête From doit correspondre au compte SMTP authentifié
# (ou à un alias "Envoyer en tant que" vérifié). Sinon DMARC/SPF échouent et Gmail
# place le message en spam ou le rejette.
_allow_custom_from = os.getenv("EMAIL_ALLOW_CUSTOM_FROM", "False").lower() in ("true", "1", "yes")
if (
    SMTP_CONFIGURED
    and EMAIL_HOST_USER
    and not _allow_custom_from
    and ("gmail.com" in (EMAIL_HOST or "").lower() or EMAIL_HOST_USER.lower().endswith("@gmail.com"))
):
    DEFAULT_FROM_EMAIL = f"{EMAIL_FROM_NAME} <{EMAIL_HOST_USER}>"

# En développement, l'email est envoyé en synchrone (backend console).
# En production, passer EMAIL_ASYNC=True pour utiliser le worker Celery.
EMAIL_ASYNC = os.getenv("EMAIL_ASYNC", "False").lower() in ("true", "1", "yes")

# URL publique du frontend (liens et logo dans les emails)
FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:3000").rstrip("/")
_default_logo_url = f"{FRONTEND_URL}/logo.png"
if not DEBUG and "localhost" in FRONTEND_URL:
    _default_logo_url = "https://prime-job-frontend.vercel.app/logo.png"
EMAIL_LOGO_URL = os.getenv("EMAIL_LOGO_URL", _default_logo_url)

# Configuration IA hybride
AI_PROVIDER = os.getenv("AI_PROVIDER", "local")  # local | openai | gemini
AI_PROVIDER_API_KEY = os.getenv("AI_PROVIDER_API_KEY", "")
AI_MODEL_NAME = os.getenv("AI_MODEL_NAME", "")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")

# Google Maps Platform (Geocoding API / Geolocation API) - clé serveur uniquement.
# La clé n'est jamais exposée au navigateur : les appels passent par /api/v1/ai/.
GOOGLE_MAPS_API_KEY = os.getenv("GOOGLE_MAPS_API_KEY", "") or os.getenv("GOOGLE_GEOLOCATION_API_KEY", "")

# Notifications push (Firebase Cloud Messaging / FCM)
# Définir FIREBASE_ENABLED=True et fournir le compte de service via
# FIREBASE_SERVICE_ACCOUNT_JSON (JSON) ou FIREBASE_SERVICE_ACCOUNT_FILE (chemin local).
FIREBASE_ENABLED = os.getenv("FIREBASE_ENABLED", "False").lower() in ("true", "1", "yes")
FIREBASE_SERVICE_ACCOUNT_JSON = os.getenv("FIREBASE_SERVICE_ACCOUNT_JSON", "")
FIREBASE_SERVICE_ACCOUNT_FILE = os.getenv("FIREBASE_SERVICE_ACCOUNT_FILE", "")


# Paiements MeSomb (Mobile Money) - SANDBOX par défaut. Aucune clé en dur.
# Ne jamais simuler un succès en production. Ne jamais créditer sans vérification effective.
PAYMENTS_ENABLED = os.getenv("PAYMENTS_ENABLED", "True").lower() in ("true", "1", "yes")
MESOMB_MODE = os.getenv("MESOMB_MODE", "sandbox").lower()  # sandbox | production
MESOMB_APPLICATION_KEY = os.getenv("MESOMB_APPLICATION_KEY", "")
MESOMB_ACCESS_KEY = os.getenv("MESOMB_ACCESS_KEY", "")
MESOMB_SECRET_KEY = os.getenv("MESOMB_SECRET_KEY", "")
MESOMB_WEBHOOK_SECRET = os.getenv("MESOMB_WEBHOOK_SECRET", "")
MESOMB_COLLECT_MODE = os.getenv("MESOMB_COLLECT_MODE", "synchronous").lower()
MESOMB_WEBHOOK_TOLERANCE_SECONDS = int(os.getenv("MESOMB_WEBHOOK_TOLERANCE_SECONDS", "300"))
MESOMB_CURRENCY = os.getenv("MESOMB_CURRENCY", "XAF")
MESOMB_COUNTRY = os.getenv("MESOMB_COUNTRY", "CM")

