"""Production settings. Fails fast on unsafe or missing configuration."""

from django.core.exceptions import ImproperlyConfigured

from .base import *
from .base import ALLOWED_HOSTS, CORS_ALLOWED_ORIGINS, CSRF_TRUSTED_ORIGINS, SECRET_KEY, env_bool

DEBUG = False
API_DOCS_PUBLIC = False  # docs/schema are restricted to Super Admin sessions

_INSECURE_PREFIXES = ("insecure-", "change-me", "changeme")
if len(SECRET_KEY) < 50 or SECRET_KEY.lower().startswith(_INSECURE_PREFIXES):
    raise ImproperlyConfigured("DJANGO_SECRET_KEY must be a unique random value of 50+ characters.")
if not ALLOWED_HOSTS or "*" in ALLOWED_HOSTS or ALLOWED_HOSTS == ["localhost", "127.0.0.1"]:
    raise ImproperlyConfigured("DJANGO_ALLOWED_HOSTS must list the real production host names.")
if not CSRF_TRUSTED_ORIGINS or any(not o.startswith("https://") for o in CSRF_TRUSTED_ORIGINS):
    raise ImproperlyConfigured("CSRF_TRUSTED_ORIGINS must be set to https:// origins.")
if any(not o.startswith("https://") for o in CORS_ALLOWED_ORIGINS):
    raise ImproperlyConfigured("CORS_ALLOWED_ORIGINS must contain only https:// origins.")
if not MALWARE_SCAN_ENABLED:
    raise ImproperlyConfigured("MALWARE_SCAN_ENABLED must not be disabled in production.")

# TLS terminates at Nginx; Django trusts only the proxy's forwarded-proto header.
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_SSL_REDIRECT = env_bool("SECURE_SSL_REDIRECT", True)
SECURE_REDIRECT_EXEMPT = [r"^api/v1/health/$", r"^api/v1/ready/$", r"^metrics$"]  # internal probes
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = False  # enable deliberately after confirming all subdomains use HTTPS
SILENCED_SYSTEM_CHECKS = ["security.W021"]  # preload is an explicit, irreversible business decision
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "same-origin"
SECURE_CROSS_ORIGIN_OPENER_POLICY = "same-origin"
X_FRAME_OPTIONS = "DENY"
SESSION_COOKIE_SECURE = True
SESSION_COOKIE_HTTPONLY = True
CSRF_COOKIE_SECURE = True
AUTH_COOKIE_SECURE = True
NUM_PROXIES = 1
REST_FRAMEWORK = {**REST_FRAMEWORK, "NUM_PROXIES": 1}
