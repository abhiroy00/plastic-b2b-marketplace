"""Base settings shared by every environment.

Environment-specific modules (development / testing / production) import from here.
All secrets and host-specific values come from environment variables; nothing
sensitive is hardcoded.
"""

import os
from datetime import timedelta
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent


def env(name: str, default: str | None = None) -> str | None:
    return os.environ.get(name, default)


def env_bool(name: str, default: bool = False) -> bool:
    value = os.environ.get(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def env_int(name: str, default: int) -> int:
    value = os.environ.get(name)
    return int(value) if value not in (None, "") else default


def env_list(name: str, default: str = "") -> list[str]:
    return [item.strip() for item in os.environ.get(name, default).split(",") if item.strip()]


ENVIRONMENT = env("APP_ENV", "development")

# SECURITY: never rely on this default outside development/testing. production.py
# refuses to start without a real value.
SECRET_KEY = env("DJANGO_SECRET_KEY", "insecure-dev-only-key-do-not-use-in-production")
DEBUG = False
ALLOWED_HOSTS = env_list("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1")

INSTALLED_APPS = [
    "django_prometheus",
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "corsheaders",
    "rest_framework",
    "rest_framework_simplejwt.token_blacklist",
    "django_filters",
    "drf_spectacular",
    "drf_spectacular_sidecar",
    "apps.core",
    "apps.accounts",
    "apps.organizations",
    "apps.sellers",
    "apps.catalog",
    "apps.inventory",
    "apps.requirements",
    "apps.assignments",
    "apps.quotations",
    "apps.orders",
    "apps.payments",
    "apps.logistics",
    "apps.notifications",
    "apps.communications",
    "apps.reviews",
    "apps.complaints",
    "apps.audit",
    "apps.analytics",
    "apps.storefront",
]

MIDDLEWARE = [
    "django_prometheus.middleware.PrometheusBeforeMiddleware",
    "apps.core.middleware.RequestIDMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "apps.core.middleware.SecurityHeadersMiddleware",
    "django_prometheus.middleware.PrometheusAfterMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

# --- Database (PostgreSQL only) ------------------------------------------------
DATABASES = {
    "default": {
        "ENGINE": "django_prometheus.db.backends.postgresql",
        "NAME": env("DB_NAME", "plastic_b2b"),
        "USER": env("DB_USER", "plastic"),
        "PASSWORD": env("DB_PASSWORD", ""),
        "HOST": env("DB_HOST", "localhost"),
        "PORT": env("DB_PORT", "5432"),
        "CONN_MAX_AGE": env_int("DB_CONN_MAX_AGE", 60),
        "CONN_HEALTH_CHECKS": True,
        "ATOMIC_REQUESTS": False,  # transactions are explicit in the service layer
        "OPTIONS": {
            "connect_timeout": 5,
            "options": f"-c statement_timeout={env_int('DB_STATEMENT_TIMEOUT_MS', 30000)}",
        },
    }
}
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# --- Cache / Redis ------------------------------------------------------------
REDIS_URL = env("REDIS_URL", "redis://localhost:6379/0")
CELERY_BROKER_URL_DEFAULT = env("CELERY_BROKER_URL", "redis://localhost:6379/1")
CELERY_RESULT_BACKEND_DEFAULT = env("CELERY_RESULT_BACKEND", "redis://localhost:6379/2")

CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.redis.RedisCache",
        "LOCATION": REDIS_URL,
        "TIMEOUT": 300,
        "OPTIONS": {"socket_connect_timeout": 2, "socket_timeout": 2},
        "KEY_PREFIX": "pcm",
    }
}

# --- Auth ---------------------------------------------------------------------
AUTH_USER_MODEL = "accounts.User"
PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.Argon2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2PasswordHasher",
]
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
        "OPTIONS": {"min_length": 12},
    },
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# Cookie names for the HttpOnly JWT pair. Tokens are never returned in response
# bodies and never stored in browser-accessible storage.
AUTH_ACCESS_COOKIE = "pcm_access"
AUTH_REFRESH_COOKIE = "pcm_refresh"
AUTH_REFRESH_COOKIE_PATH = "/api/v1/auth/"
AUTH_COOKIE_SAMESITE = "Lax"
AUTH_COOKIE_SECURE = False  # overridden to True in production

# Brute-force protection (per normalised email, independent of IP throttling).
LOGIN_MAX_FAILED_ATTEMPTS = env_int("LOGIN_MAX_FAILED_ATTEMPTS", 5)
LOGIN_LOCKOUT_SECONDS = env_int("LOGIN_LOCKOUT_SECONDS", 900)

# Email OTP (verification + password reset). Codes are 6 digits, single use, short-lived.
OTP_LENGTH = env_int("OTP_LENGTH", 6)
OTP_TTL_SECONDS = env_int("OTP_TTL_SECONDS", 600)
OTP_MAX_ATTEMPTS = env_int("OTP_MAX_ATTEMPTS", 5)
OTP_RESEND_COOLDOWN_SECONDS = env_int("OTP_RESEND_COOLDOWN_SECONDS", 60)

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=env_int("JWT_ACCESS_MINUTES", 15)),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=env_int("JWT_REFRESH_DAYS", 7)),
    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": True,
    "UPDATE_LAST_LOGIN": False,
    "ALGORITHM": "HS256",
    "SIGNING_KEY": SECRET_KEY,
    "AUTH_HEADER_TYPES": ("Bearer",),
    "USER_ID_FIELD": "id",
    "USER_ID_CLAIM": "user_id",
}

# --- CSRF / CORS --------------------------------------------------------------
CSRF_COOKIE_NAME = "pcm_csrf"
CSRF_COOKIE_HTTPONLY = False  # SPA reads it and echoes it in X-CSRFToken
CSRF_COOKIE_SAMESITE = "Lax"
CSRF_HEADER_NAME = "HTTP_X_CSRFTOKEN"
CSRF_TRUSTED_ORIGINS = env_list("CSRF_TRUSTED_ORIGINS")
CORS_ALLOWED_ORIGINS = env_list("CORS_ALLOWED_ORIGINS")
CORS_ALLOW_CREDENTIALS = True
CORS_ALLOW_HEADERS = ["accept", "content-type", "x-csrftoken", "x-request-id"]
CORS_EXPOSE_HEADERS = ["x-request-id"]

# --- DRF ----------------------------------------------------------------------
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": ["apps.accounts.authentication.CookieJWTAuthentication"],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
    "DEFAULT_PARSER_CLASSES": ["rest_framework.parsers.JSONParser"],
    "DEFAULT_PAGINATION_CLASS": "apps.core.pagination.StandardPagination",
    "PAGE_SIZE": 20,
    "DEFAULT_FILTER_BACKENDS": [
        "django_filters.rest_framework.DjangoFilterBackend",
        "rest_framework.filters.OrderingFilter",
    ],
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "EXCEPTION_HANDLER": "apps.core.exceptions.api_exception_handler",
    "DEFAULT_THROTTLE_CLASSES": [
        "rest_framework.throttling.AnonRateThrottle",
        "rest_framework.throttling.UserRateThrottle",
    ],
    "DEFAULT_THROTTLE_RATES": {
        "anon": env("THROTTLE_ANON", "60/min"),
        "user": env("THROTTLE_USER", "240/min"),
        "login": env("THROTTLE_LOGIN", "10/min"),
        "otp": env("THROTTLE_OTP", "5/min"),
        "register": env("THROTTLE_REGISTER", "10/min"),
        # Public storefront: one page view makes several calls, so it gets its own budget.
        "storefront": env("THROTTLE_STOREFRONT", "300/min"),
    },
    "NUM_PROXIES": env_int("NUM_PROXIES", 0),
}

SPECTACULAR_SETTINGS = {
    "TITLE": "Plastic Raw Material B2B Marketplace API",
    "DESCRIPTION": "Foundation API (Phase 1). Business modules arrive in later phases.",
    "VERSION": "0.1.0",
    "SERVE_INCLUDE_SCHEMA": False,
    "SERVE_PERMISSIONS": ["apps.core.permissions.DocsAccess"],
    "SWAGGER_UI_DIST": "SIDECAR",
    "SWAGGER_UI_FAVICON_HREF": "SIDECAR",
    "REDOC_DIST": "SIDECAR",
    "COMPONENT_SPLIT_REQUEST": True,
    "SCHEMA_PATH_PREFIX": r"/api/v1",
    "ENUM_NAME_OVERRIDES": {
        "SellerVerificationStatusEnum": "apps.sellers.models.SellerVerificationStatus",
        "ListingStatusEnum": "apps.inventory.models.ListingStatus",
        "RequirementStatusEnum": "apps.requirements.models.RequirementStatus",
        "AssignmentStatusEnum": "apps.assignments.models.AssignmentStatus",
        "RequirementBookingModeEnum": "apps.requirements.models.RequirementBookingMode",
        "QuotationStatusEnum": "apps.quotations.models.QuotationStatus",
        "OrderStatusEnum": "apps.orders.models.OrderStatus",
        "PaymentStatusEnum": "apps.payments.models.PaymentStatus",
        "SellerPayoutStatusEnum": "apps.payments.models.SellerPayoutStatus",
        "ShipmentStatusEnum": "apps.logistics.models.ShipmentStatus",
        "NotificationTypeEnum": "apps.notifications.models.NotificationType",
        "MessageSenderRoleEnum": "apps.communications.models.MessageSenderRole",
        "MessageAudienceEnum": "apps.communications.models.MessageAudience",
        "ComplaintStatusEnum": "apps.complaints.models.ComplaintStatus",
        "ComplaintRaisedByEnum": "apps.complaints.models.ComplaintRaisedBy",
    },
}
API_DOCS_PUBLIC = False  # development.py enables; production requires Super Admin

# --- i18n / time --------------------------------------------------------------
LANGUAGE_CODE = "en-us"
TIME_ZONE = env("TIME_ZONE", "Asia/Kolkata")  # stored as UTC, displayed in this zone
USE_I18N = True
USE_TZ = True
PLATFORM_DEFAULT_CURRENCY = env("PLATFORM_DEFAULT_CURRENCY", "INR")

# --- Static / media -----------------------------------------------------------
STATIC_URL = "/static/"
STATIC_ROOT = Path(env("STATIC_ROOT", str(BASE_DIR / "staticfiles")))
MEDIA_URL = "/media/"
MEDIA_ROOT = Path(env("MEDIA_ROOT", str(BASE_DIR / "media")))
# KYC and other sensitive documents live outside any web-served path and are only
# ever streamed through authorised API views.
PRIVATE_MEDIA_ROOT = Path(env("PRIVATE_MEDIA_ROOT", str(BASE_DIR / "private_media")))

DATA_UPLOAD_MAX_MEMORY_SIZE = 5 * 1024 * 1024
FILE_UPLOAD_MAX_MEMORY_SIZE = 5 * 1024 * 1024
UPLOAD_MAX_BYTES = env_int("UPLOAD_MAX_BYTES", 10 * 1024 * 1024)
UPLOAD_ALLOWED_TYPES = {"application/pdf", "image/jpeg", "image/png"}

# Malware scanning (ClamAV via clamd). Secure by default: production.py refuses to
# start with this off. May only be disabled in development, where ClamAV may not
# be installed - uploads are then marked "skipped_dev", never "clean".
MALWARE_SCAN_ENABLED = env_bool("MALWARE_SCAN_ENABLED", True)
CLAMAV_HOST = env("CLAMAV_HOST", "localhost")
CLAMAV_PORT = env_int("CLAMAV_PORT", 3310)

ADMIN_ENABLED = env_bool("DJANGO_ADMIN_ENABLED", False)
ADMIN_URL = env("DJANGO_ADMIN_URL", "internal-admin/")

# --- Feature flags (providers behind interfaces; all off by default) ----------
FEATURE_FLAGS = {
    "SMS_NOTIFICATIONS": env_bool("FEATURE_SMS_NOTIFICATIONS", False),
    "SMS_OTP": env_bool("FEATURE_SMS_OTP", False),
    "WHATSAPP": env_bool("FEATURE_WHATSAPP", False),
    "RAZORPAY": env_bool("FEATURE_RAZORPAY", False),
    "REALTIME_MESSAGING": env_bool("FEATURE_REALTIME_MESSAGING", False),
}

# Razorpay (Phase 9). Only used when FEATURE_FLAGS["RAZORPAY"] is True; with it off
# (the default - no real credentials in this dev environment) apps.payments uses a
# clearly-labelled local dev stub instead of calling out to Razorpay at all.
RAZORPAY_KEY_ID = env("RAZORPAY_KEY_ID", "")
RAZORPAY_KEY_SECRET = env("RAZORPAY_KEY_SECRET", "")

# --- Email (console backend by default; no paid services needed locally) -------
EMAIL_BACKEND = env("EMAIL_BACKEND", "django.core.mail.backends.console.EmailBackend")
DEFAULT_FROM_EMAIL = env("DEFAULT_FROM_EMAIL", "no-reply@localhost")
EMAIL_HOST = env("EMAIL_HOST", "localhost")
EMAIL_PORT = env_int("EMAIL_PORT", 25)
EMAIL_HOST_USER = env("EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = env("EMAIL_HOST_PASSWORD", "")
EMAIL_USE_TLS = env_bool("EMAIL_USE_TLS", False)

# --- Celery -------------------------------------------------------------------
CELERY_BROKER_URL = CELERY_BROKER_URL_DEFAULT
CELERY_RESULT_BACKEND = CELERY_RESULT_BACKEND_DEFAULT
CELERY_TIMEZONE = "UTC"
CELERY_TASK_ACKS_LATE = True
CELERY_TASK_REJECT_ON_WORKER_LOST = True
CELERY_WORKER_PREFETCH_MULTIPLIER = 1
CELERY_WORKER_CONCURRENCY = env_int("CELERY_CONCURRENCY", 2)
CELERY_WORKER_MAX_TASKS_PER_CHILD = 500
CELERY_TASK_SOFT_TIME_LIMIT = 60
CELERY_TASK_TIME_LIMIT = 90
CELERY_RESULT_EXPIRES = 3600
CELERY_WORKER_SEND_TASK_EVENTS = True  # consumed by the celery-exporter (monitoring profile)
CELERY_TASK_SEND_SENT_EVENT = True
CELERY_BROKER_CONNECTION_RETRY_ON_STARTUP = True
CELERY_BROKER_TRANSPORT_OPTIONS = {"visibility_timeout": 3600, "socket_timeout": 5}
CELERY_BEAT_SCHEDULE = {
    "flush-expired-refresh-tokens": {
        "task": "apps.core.tasks.flush_expired_tokens",
        "schedule": 60 * 60 * 24,
    },
    "expire-due-quotations": {
        "task": "apps.quotations.tasks.expire_due_quotations",
        "schedule": 60 * 60,  # hourly; D-08 validity is 7 days, so hourly granularity is plenty
    },
}

# --- Logging ------------------------------------------------------------------
LOG_LEVEL = env("LOG_LEVEL", "INFO")
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "filters": {
        "request_id": {"()": "apps.core.logging.RequestIDFilter"},
        "redact": {"()": "apps.core.logging.RedactionFilter"},
    },
    "formatters": {"json": {"()": "apps.core.logging.JSONFormatter"}},
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "json",
            "filters": ["request_id", "redact"],
        }
    },
    "root": {"handlers": ["console"], "level": LOG_LEVEL},
    "loggers": {
        "django.request": {"handlers": ["console"], "level": "WARNING", "propagate": False},
    },
}
