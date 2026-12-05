from django.conf import settings
from django.db import models

from apps.core.models import TimeStampedModel
from apps.core.storage import private_storage
from apps.orders.models import Order
from apps.sellers.models import SellerProfile


class PaymentStatus(models.TextChoices):
    CREATED = "created", "Created"
    PAID = "paid", "Paid"
    FAILED = "failed", "Failed"


class Payment(TimeStampedModel):
    """One Razorpay payment attempt per order (D-03: platform collects, manual
    seller payout later). With ``FEATURE_FLAGS['RAZORPAY']`` off (this dev
    environment has no real credentials) a clearly-labelled local stub order
    id is used instead of calling Razorpay. GST/commission are snapshotted
    here only once payment is confirmed, at the then-current
    ``PlatformSetting`` rates (D-02, D-04)."""

    order = models.OneToOneField(Order, on_delete=models.PROTECT, related_name="payment")
    status = models.CharField(
        max_length=10, choices=PaymentStatus.choices, default=PaymentStatus.CREATED
    )
    razorpay_order_id = models.CharField(max_length=100, blank=True)
    razorpay_payment_id = models.CharField(max_length=100, blank=True)
    razorpay_signature = models.CharField(max_length=255, blank=True)
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    gst_percent = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    gst_amount = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    commission_percent = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    commission_amount = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    seller_net_amount = models.DecimalField(max_digits=14, decimal_places=2, null=True, blank=True)
    paid_at = models.DateTimeField(null=True, blank=True)
    failure_reason = models.CharField(max_length=500, blank=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(status__in=PaymentStatus.values), name="payment_status_valid"
            ),
            models.CheckConstraint(condition=models.Q(amount__gt=0), name="payment_amount_gt_0"),
        ]

    def __str__(self) -> str:
        return f"Payment for {self.order.public_id} ({self.status})"


class Invoice(TimeStampedModel):
    """One invoice per order (D-01: platform invoices the customer, referencing
    the seller by organisation name per D-05). **Development placeholder
    only** - GST calculation uses the flat configurable rate from D-02, not
    real tax-advisor rules; never relied on for an actual filing."""

    order = models.OneToOneField(Order, on_delete=models.PROTECT, related_name="invoice")
    public_id = models.CharField(max_length=20, unique=True, editable=False)
    pdf_file = models.FileField(upload_to="invoices/", storage=private_storage)
    gst_percent = models.DecimalField(max_digits=5, decimal_places=2)
    gst_amount = models.DecimalField(max_digits=14, decimal_places=2)
    total_with_gst = models.DecimalField(max_digits=14, decimal_places=2)
    issued_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        return self.public_id


class SellerPayoutStatus(models.TextChoices):
    PENDING = "pending", "Pending"
    PAID = "paid", "Paid"


class SellerPayout(TimeStampedModel):
    """Manual payout tracking (D-03) - no automated payout/escrow integration."""

    order = models.OneToOneField(Order, on_delete=models.PROTECT, related_name="payout")
    seller_profile = models.ForeignKey(
        SellerProfile, on_delete=models.PROTECT, related_name="payouts"
    )
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    status = models.CharField(
        max_length=10, choices=SellerPayoutStatus.choices, default=SellerPayoutStatus.PENDING
    )
    paid_at = models.DateTimeField(null=True, blank=True)
    paid_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="+"
    )
    note = models.CharField(max_length=500, blank=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(status__in=SellerPayoutStatus.values),
                name="payout_status_valid",
            ),
            models.CheckConstraint(condition=models.Q(amount__gt=0), name="payout_amount_gt_0"),
        ]
        indexes = [
            models.Index(fields=["seller_profile", "status"], name="payout_seller_status_idx"),
        ]

    def __str__(self) -> str:
        return f"Payout for {self.order.public_id} ({self.status})"
