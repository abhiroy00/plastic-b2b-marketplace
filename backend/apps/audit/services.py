import hashlib

from apps.core.logging import request_id_var

from .models import AuditLog


class AuditAction:
    LOGIN_SUCCESS = "auth.login.success"
    LOGIN_FAILED = "auth.login.failed"
    LOGIN_LOCKED = "auth.login.locked"
    LOGOUT = "auth.logout"
    TOKEN_REFRESH_FAILED = "auth.refresh.failed"  # noqa: S105  # nosec B105 - event name, not a secret
    REGISTER = "auth.register"
    EMAIL_VERIFICATION_REQUESTED = "auth.email_verification.requested"
    EMAIL_VERIFIED = "auth.email_verification.confirmed"
    PASSWORD_RESET_REQUESTED = "auth.password_reset.requested"  # noqa: S105  # nosec B105
    PASSWORD_RESET_COMPLETED = "auth.password_reset.completed"  # noqa: S105  # nosec B105
    PASSWORD_CHANGED = "auth.password.changed"  # noqa: S105  # nosec B105
    PROFILE_UPDATED = "auth.profile.updated"
    ORGANIZATION_PROFILE_UPDATED = "organization.profile.updated"
    SELLER_DOCUMENT_UPLOADED = "seller.document.uploaded"
    SELLER_SUBMITTED_FOR_REVIEW = "seller.submitted_for_review"
    SELLER_DOCUMENT_DOWNLOADED = "seller.document.downloaded"
    SELLER_APPROVED = "seller.approved"
    SELLER_REJECTED = "seller.rejected"
    SELLER_RESUBMISSION_REQUESTED = "seller.resubmission_requested"
    SELLER_SUSPENDED = "seller.suspended"
    SELLER_REINSTATED = "seller.reinstated"
    CATALOG_CATEGORY_CREATED = "catalog.category.created"
    CATALOG_CATEGORY_UPDATED = "catalog.category.updated"
    CATALOG_ATTRIBUTE_CREATED = "catalog.attribute.created"
    CATALOG_ATTRIBUTE_UPDATED = "catalog.attribute.updated"
    CATALOG_GRADE_CREATED = "catalog.grade.created"
    CATALOG_GRADE_UPDATED = "catalog.grade.updated"
    LISTING_CREATED = "listing.created"
    LISTING_UPDATED = "listing.updated"
    LISTING_APPROVED = "listing.approved"
    LISTING_REJECTED = "listing.rejected"
    LISTING_ACTIVATED = "listing.activated"
    LISTING_DEACTIVATED = "listing.deactivated"
    INVENTORY_ADJUSTED = "inventory.adjusted"
    REQUIREMENT_SUBMITTED = "requirement.submitted"
    REQUIREMENT_CANCELLED = "requirement.cancelled"
    REQUIREMENT_ESCALATED = "requirement.escalated"
    ASSIGNMENT_CREATED = "assignment.created"
    ASSIGNMENT_ACCEPTED = "assignment.accepted"
    ASSIGNMENT_REJECTED = "assignment.rejected"
    QUOTATION_SUBMITTED = "quotation.submitted"
    QUOTATION_REVISION_REQUESTED = "quotation.revision_requested"
    QUOTATION_SHARED = "quotation.shared"
    QUOTATION_APPROVED = "quotation.approved"
    QUOTATION_REJECTED = "quotation.rejected"
    ORDER_CONFIRMED = "order.confirmed"
    ORDER_CANCELLED = "order.cancelled"
    ORDER_PAYMENT_CONFIRMED = "order.payment.confirmed"  # nosec B105
    ORDER_PAYMENT_FAILED = "order.payment.failed"  # nosec B105
    ORDER_PAYMENT_RETRY = "order.payment.retry"  # nosec B105
    PAYMENT_ORDER_CREATED = "payment.order.created"  # nosec B105
    PAYMENT_CONFIRMED = "payment.confirmed"  # nosec B105
    PAYMENT_FAILED = "payment.failed"  # nosec B105
    INVOICE_GENERATED = "invoice.generated"
    PAYOUT_MARKED_PAID = "payout.marked_paid"  # nosec B105
    PLATFORM_SETTINGS_UPDATED = "platform_settings.updated"
    SHIPMENT_DISPATCHED = "shipment.dispatched"
    SHIPMENT_IN_TRANSIT = "shipment.in_transit"
    SHIPMENT_DELIVERED = "shipment.delivered"
    SHIPMENT_DELIVERY_FAILED = "shipment.delivery_failed"
    SHIPMENT_REDISPATCHED = "shipment.redispatched"
    ORDER_COMPLETED = "order.completed"
    MESSAGE_RELAYED = "communication.message.relayed"
    REVIEW_HIDDEN = "review.hidden"
    REVIEW_UNHIDDEN = "review.unhidden"
    COMPLAINT_MARKED_IN_REVIEW = "complaint.marked_in_review"
    COMPLAINT_RESOLVED = "complaint.resolved"
    COMPLAINT_REJECTED = "complaint.rejected"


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
