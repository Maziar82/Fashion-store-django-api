from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction

from apps.inventory.services import commit_sale, release_stock
from apps.orders.services import transition_order_status

from .gateways import MockGateway
from .models import Payment, PaymentCallbackLog


class PaymentError(ValidationError):
    pass


@transaction.atomic
def initiate_payment(order):
    if order.status != order.Status.PENDING:
        raise PaymentError("Order is not awaiting payment.")
    gateway = MockGateway()
    result = gateway.initiate(order.grand_total)
    payment = Payment.objects.create(
        order=order,
        provider=gateway.name,
        provider_reference=result["provider_reference"],
        amount=order.grand_total,
    )
    return payment


@transaction.atomic
def process_callback(*, provider_reference: str, result: str, idempotency_key: str, raw_payload: dict):
    """
    result: "success" | "failure" | "timeout"
    Duplicate callbacks (same idempotency_key) are logged once and ignored
    on retry — never double-credit or double-fail an order.
    """
    if PaymentCallbackLog.objects.filter(idempotency_key=idempotency_key).exists():
        return None  # already processed — duplicate callback, safe no-op

    payment = Payment.objects.select_for_update().get(provider_reference=provider_reference)
    # Never trust a client/webhook-supplied amount without cross-checking the order.
    if payment.amount != payment.order.grand_total:
        raise PaymentError("Payment amount does not match order total.")

    PaymentCallbackLog.objects.create(
        payment=payment, idempotency_key=idempotency_key, raw_payload=raw_payload
    )

    if payment.status != Payment.Status.INITIATED:
        return payment  # already finalized — ignore late duplicate

    order = payment.order
    if result == "success":
        payment.status = Payment.Status.SUCCESS
        for item in order.items.select_related("variant"):
            commit_sale(item.variant, item.quantity, reference=order.order_number)
        transition_order_status(order, order.Status.PAID)
    elif result == "timeout":
        payment.status = Payment.Status.TIMEOUT
        for item in order.items.select_related("variant"):
            release_stock(item.variant, item.quantity, reference=order.order_number)
        transition_order_status(order, order.Status.PAYMENT_FAILED)
    else:
        payment.status = Payment.Status.FAILED
        for item in order.items.select_related("variant"):
            release_stock(item.variant, item.quantity, reference=order.order_number)
        transition_order_status(order, order.Status.PAYMENT_FAILED)

    payment.save(update_fields=["status", "updated_at"])
    return payment
