"""
Phase 10/11 — checkout and order state machine.
Checkout is atomic: validate cart -> validate stock/coupon/address ->
reserve stock -> create order+items -> clear cart. Safe to retry via
idempotency_key (Phase 26: refresh-during-checkout).
"""
import uuid
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import transaction

from apps.inventory.services import reserve_stock, InsufficientStockError
from apps.promotions.services import calculate_discount, validate_coupon, InvalidCouponError

from .models import Order, OrderItem


class CheckoutError(ValidationError):
    pass


def _generate_order_number():
    return f"ORD-{uuid.uuid4().hex[:10].upper()}"


@transaction.atomic
def checkout(*, user, cart, shipping_address, idempotency_key: str | None = None,
             shipping_total: Decimal = Decimal("0")):
    if idempotency_key:
        existing = Order.objects.filter(idempotency_key=idempotency_key).first()
        if existing:
            return existing  # safe retry: return the already-created order

    if not cart.items.exists():
        raise CheckoutError("Cart is empty.")
    if shipping_address is None or shipping_address.user_id != user.id:
        raise CheckoutError("A valid shipping address is required.")

    items = list(cart.items.select_related("variant", "variant__product").select_for_update(of=("self",)))
    subtotal = sum((item.line_total() for item in items), start=Decimal("0"))

    discount_total = Decimal("0")
    coupon = cart.coupon
    if coupon:
        try:
            validate_coupon(coupon, user, subtotal, cart=cart)
        except InvalidCouponError as exc:
            raise CheckoutError(str(exc)) from exc
        discount_total = calculate_discount(coupon, subtotal)

    grand_total = subtotal - discount_total + shipping_total

    order = Order.objects.create(
        order_number=_generate_order_number(),
        user=user,
        shipping_address=shipping_address,
        subtotal=subtotal,
        discount_total=discount_total,
        shipping_total=shipping_total,
        grand_total=grand_total,
        coupon=coupon,
        idempotency_key=idempotency_key,
    )

    for item in items:
        variant = item.variant
        if not variant.is_active or variant.product.status != variant.product.Status.ACTIVE:
            raise CheckoutError(f"{variant.sku} is no longer available.")
        try:
            reserve_stock(variant, item.quantity, reference=order.order_number)
        except InsufficientStockError as exc:
            raise CheckoutError(str(exc)) from exc

        OrderItem.objects.create(
            order=order,
            variant=variant,
            product_name_snapshot=variant.product.name,
            sku_snapshot=variant.sku,
            unit_price_snapshot=variant.price,
            quantity=item.quantity,
        )

    if coupon:
        from apps.promotions.models import CouponRedemption
        CouponRedemption.objects.create(coupon=coupon, user=user, order=order)

    cart.items.all().delete()
    cart.coupon = None
    cart.save(update_fields=["coupon"])

    return order


def transition_order_status(order: Order, new_status: str):
    allowed = Order.TRANSITIONS.get(order.status, set())
    if new_status not in allowed:
        raise CheckoutError(f"Cannot transition order from {order.status} to {new_status}.")
    order.status = new_status
    order.save(update_fields=["status", "updated_at"])
    return order
