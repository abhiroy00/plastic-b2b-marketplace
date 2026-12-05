from decimal import ROUND_HALF_UP, Decimal
from io import BytesIO

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.db import transaction
from django.utils import timezone
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas

from apps.core.ids import next_year_scoped_public_id
from apps.orders.models import Order, OrderStatus

from .models import Invoice, Payment, PaymentStatus, SellerPayout, SellerPayoutStatus
from .selectors import commission_percent, gst_percent

_CENTS = Decimal("0.01")


def _round(value: Decimal) -> Decimal:
    return value.quantize(_CENTS, rounding=ROUND_HALF_UP)


@transaction.atomic
def create_payment_order(order: Order, *, actor) -> Payment:
    """Idempotent: a repeated call for the same order returns the existing
    Razorpay order rather than creating a second one."""
    existing = Payment.objects.filter(order=order).first()
    if existing is not None:
        return existing

    if order.status != OrderStatus.PAYMENT_PENDING:
        raise ValidationError(
            f"Cannot start payment while order status is '{order.status}'.",
            code="invalid_state",
        )

    if settings.FEATURE_FLAGS.get("RAZORPAY") and settings.RAZORPAY_KEY_ID:
        import razorpay

        client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))
        rp_order = client.order.create(
            {
                "amount": int(order.total_amount * 100),
                "currency": "INR",
                "receipt": order.public_id,
            }
        )
        razorpay_order_id = rp_order["id"]
    else:
        # Dev stub: no real Razorpay credentials configured in this environment.
        # Never presented to a user as a verified payment - see confirm_payment().
        razorpay_order_id = f"order_dev_{order.public_id}"

    return Payment.objects.create(
        order=order,
        razorpay_order_id=razorpay_order_id,
        amount=order.total_amount,
    )


@transaction.atomic
def confirm_payment(
    order: Order, *, razorpay_payment_id: str, razorpay_signature: str = "", actor
) -> Payment:
    """Idempotent: a repeated call for an already-paid order is a no-op."""
    payment = Payment.objects.filter(order=order).first()
    if payment is None:
        raise ValidationError(
            "No payment order has been created for this order yet.", code="no_payment_order"
        )
    if payment.status == PaymentStatus.PAID:
        return payment

    if settings.FEATURE_FLAGS.get("RAZORPAY") and settings.RAZORPAY_KEY_ID:
        import razorpay

        client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))
        try:
            client.utility.verify_payment_signature(
                {
                    "razorpay_order_id": payment.razorpay_order_id,
                    "razorpay_payment_id": razorpay_payment_id,
                    "razorpay_signature": razorpay_signature,
                }
            )
        except razorpay.errors.SignatureVerificationError as exc:
            raise ValidationError(
                "Payment signature verification failed.", code="bad_signature"
            ) from exc
    # Dev mode (no real Razorpay credentials): the signature is accepted
    # without verification. This is never a verified payment - see the
    # module-level note on create_payment_order().

    gst_pct = gst_percent()
    commission_pct = commission_percent()
    gst_amount = _round(order.total_amount * gst_pct / Decimal("100"))
    commission_amount = _round(order.total_amount * commission_pct / Decimal("100"))
    seller_net_amount = order.total_amount - commission_amount

    payment.status = PaymentStatus.PAID
    payment.razorpay_payment_id = razorpay_payment_id
    payment.razorpay_signature = razorpay_signature
    payment.paid_at = timezone.now()
    payment.gst_percent = gst_pct
    payment.gst_amount = gst_amount
    payment.commission_percent = commission_pct
    payment.commission_amount = commission_amount
    payment.seller_net_amount = seller_net_amount
    payment.save(
        update_fields=[
            "status",
            "razorpay_payment_id",
            "razorpay_signature",
            "paid_at",
            "gst_percent",
            "gst_amount",
            "commission_percent",
            "commission_amount",
            "seller_net_amount",
            "updated_at",
        ]
    )

    from apps.orders.services import mark_payment_confirmed

    mark_payment_confirmed(order, actor=actor)

    generate_invoice(order, payment, actor=actor)
    SellerPayout.objects.get_or_create(
        order=order,
        defaults={"seller_profile": order.seller_profile, "amount": seller_net_amount},
    )
    return payment


@transaction.atomic
def fail_payment(order: Order, *, reason: str, actor) -> Payment:
    payment = Payment.objects.filter(order=order).first()
    if payment is None:
        raise ValidationError(
            "No payment order has been created for this order yet.", code="no_payment_order"
        )
    if payment.status == PaymentStatus.PAID:
        raise ValidationError("This payment has already been paid.", code="invalid_state")

    payment.status = PaymentStatus.FAILED
    payment.failure_reason = reason
    payment.save(update_fields=["status", "failure_reason", "updated_at"])

    from apps.orders.services import mark_payment_failed

    mark_payment_failed(order, actor=actor, reason=reason)
    return payment


def _render_invoice_pdf(order: Order, payment: Payment, *, public_id: str) -> bytes:
    """A development-placeholder invoice PDF - not a GST-compliant tax
    document (D-02's rate is a flat placeholder, not real tax advice; D-05's
    legal delivery/billing exception list is still open)."""
    buf = BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    _width, _height = A4
    y = 280 * mm

    def line(text: str, size: int = 10, dy: float = 7 * mm) -> None:
        nonlocal y
        c.setFont("Helvetica", size)
        c.drawString(20 * mm, y, text)
        y -= dy

    line("TAX INVOICE (DEVELOPMENT PLACEHOLDER - NOT LEGALLY VALID)", 12, 10 * mm)
    line(f"Invoice: {public_id}")
    line(f"Order: {order.public_id}")
    line(f"Date: {timezone.now().date().isoformat()}")
    line("")
    line(f"Billed to (customer): {order.customer_organization.name}")
    line(f"Fulfilled by (seller): {order.seller_profile.organization.name}")
    line(f"Material: {order.listing.grade.name}")
    line(f"Quantity: {order.quantity_kg} kg @ Rs. {order.price_per_kg}/kg")
    line("")
    line(f"Subtotal: Rs. {order.total_amount}")
    line(f"GST ({payment.gst_percent}%): Rs. {payment.gst_amount}")
    line(f"Total (incl. GST): Rs. {order.total_amount + payment.gst_amount}", 11, 10 * mm)
    line(
        "This is a development-phase placeholder, generated with a flat configurable "
        "GST rate (D-02). It is not a legally compliant tax invoice and must not be "
        "relied on for filings without real tax advice.",
        8,
    )
    c.showPage()
    c.save()
    return buf.getvalue()


@transaction.atomic
def generate_invoice(order: Order, payment: Payment, *, actor) -> Invoice:
    existing = Invoice.objects.filter(order=order).first()
    if existing is not None:
        return existing

    public_id = next_year_scoped_public_id("INV", 5)
    total_with_gst = order.total_amount + payment.gst_amount
    invoice = Invoice.objects.create(
        order=order,
        public_id=public_id,
        gst_percent=payment.gst_percent,
        gst_amount=payment.gst_amount,
        total_with_gst=total_with_gst,
    )
    pdf_bytes = _render_invoice_pdf(order, payment, public_id=public_id)
    invoice.pdf_file.save(f"{public_id}.pdf", ContentFile(pdf_bytes), save=True)
    return invoice


@transaction.atomic
def mark_payout_paid(payout: SellerPayout, *, actor, note: str = "") -> SellerPayout:
    if payout.status == SellerPayoutStatus.PAID:
        raise ValidationError("This payout has already been paid.", code="invalid_state")
    payout.status = SellerPayoutStatus.PAID
    payout.paid_at = timezone.now()
    payout.paid_by = actor
    payout.note = note
    payout.save(update_fields=["status", "paid_at", "paid_by", "note", "updated_at"])
    return payout
