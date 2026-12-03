from .base import *

DEBUG = False
SECRET_KEY = "test-only-secret-key-not-for-any-real-use-0123456789"  # nosec B105 - tests only
SIMPLE_JWT = {**SIMPLE_JWT, "SIGNING_KEY": SECRET_KEY}
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]  # speed only; tests only
CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}
EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
CELERY_TASK_ALWAYS_EAGER = True
CELERY_TASK_EAGER_PROPAGATES = True
API_DOCS_PUBLIC = False
ADMIN_ENABLED = False
# No ClamAV daemon in the test environment; uploads are marked "skipped_dev", never "clean".
MALWARE_SCAN_ENABLED = False
LOGGING["root"]["level"] = "WARNING"
REST_FRAMEWORK = {
    **REST_FRAMEWORK,
    "DEFAULT_THROTTLE_RATES": {
        **REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"],
        "anon": "10000/min",
        "user": "10000/min",
        "login": "10000/min",
        "otp": "10000/min",
        "register": "10000/min",
    },
}
