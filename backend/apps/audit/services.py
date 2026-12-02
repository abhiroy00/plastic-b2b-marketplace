import hashlib

from apps.core.logging import request_id_var

from .models import AuditLog


class AuditAction:
    LOGIN_SUCCESS = "auth.login.success"
    LOGIN_FAILED = "auth.login.failed"
    LOGIN_LOCKED = "auth.login.locked"
    LOGOUT = "auth.logout"
    TOKEN_REFRESH_FAILED = "auth.refresh.failed"  # noqa: S105  # nosec B105 - event name, not a secret


def client_ip(request) -> str | None:
    """Client IP as resolved by the trusted proxy count (NUM_PROXIES), not raw headers."""
    from rest_framework.throttling import BaseThrottle

    return BaseThrottle().get_ident(request) or None


def hash_identifier(value: str) -> str:
    """Short one-way hash so failed-login records never store raw email addresses."""
    return hashlib.sha256(value.strip().lower().encode()).hexdigest()[:16]


def record_audit(
    action: str,
    *,
    actor=None,
    target_type: str = "",
    target_id: str = "",
    metadata: dict | None = None,
    request=None,
) -> AuditLog:
    return AuditLog.objects.create(
        actor=actor if getattr(actor, "pk", None) else None,
        actor_public_id=getattr(actor, "public_id", "") if actor else "",
        action=action,
        target_type=target_type,
        target_id=target_id,
        metadata=metadata or {},
        ip_address=client_ip(request) if request is not None else None,
        request_id=request_id_var.get() if request_id_var.get() != "-" else "",
    )
