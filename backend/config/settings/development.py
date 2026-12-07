from .base import *
from .base import env_bool, env_list

DEBUG = env_bool("DJANGO_DEBUG", True)
ALLOWED_HOSTS = ["*"] if DEBUG else ALLOWED_HOSTS
API_DOCS_PUBLIC = True
ADMIN_ENABLED = True
# Off by default: most local setups have no ClamAV daemon. Set MALWARE_SCAN_ENABLED=true
# once one is running (e.g. via Docker) to exercise real scanning locally.
MALWARE_SCAN_ENABLED = env_bool("MALWARE_SCAN_ENABLED", False)

CORS_ALLOWED_ORIGINS = env_list("CORS_ALLOWED_ORIGINS", "http://localhost:5173")
CSRF_TRUSTED_ORIGINS = env_list("CSRF_TRUSTED_ORIGINS", "http://localhost:5173")

REST_FRAMEWORK = {
    **REST_FRAMEWORK,
    "DEFAULT_RENDERER_CLASSES": [
        "rest_framework.renderers.JSONRenderer",
        "rest_framework.renderers.BrowsableAPIRenderer",
    ],
}

# Opt-out for machines without Redis/Docker: in-process cache, and background tasks run
# inline. Development only - every other environment keeps Redis and a real worker.
if not env_bool("USE_REDIS", True):
    CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}
    CELERY_TASK_ALWAYS_EAGER = True
    CELERY_TASK_EAGER_PROPAGATES = True
    CELERY_BROKER_URL = "memory://"
    CELERY_RESULT_BACKEND = "cache+memory://"
