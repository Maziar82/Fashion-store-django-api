"""Phase 13 — coupon validation and discount calculation. Always server-side."""
from decimal import Decimal

from django.core.exceptions import ValidationError
from django.utils import timezone


class InvalidCouponError(ValidationError):
    pass


def validate_coupon(coupon, user, subtotal: Decimal, cart=None):
    now = timezone.now()
    if not coupon.is_active:
        raise InvalidCouponError("Coupon is not active.")
    if not (coupon.valid_from <= now <= coupon.valid_until):
        raise InvalidCouponError("Coupon has expired or is not yet valid.")
    if subtotal < coupon.minimum_order_amount:
        raise InvalidCouponError(f"Order must be at least {coupon.minimum_order_amount}.")
    if coupon.max_uses_total is not None and coupon.redemptions.count() >= coupon.max_uses_total:
        raise InvalidCouponError("Coupon usage limit reached.")
    if coupon.max_uses_per_user is not None:
        user_uses = coupon.redemptions.filter(user=user).count()
        if user_uses >= coupon.max_uses_per_user:
            raise InvalidCouponError("You have already used this coupon.")

    restricted_categories = coupon.applicable_categories.exists()
    restricted_products = coupon.applicable_products.exists()
    if (restricted_categories or restricted_products) and cart is not None:
        eligible = False
        for item in cart.items.select_related("variant__product", "variant__product__category"):
            product = item.variant.product
            if restricted_products and product in coupon.applicable_products.all():
                eligible = True
                break
            if restricted_categories and product.category in coupon.applicable_categories.all():
                eligible = True
                break
        if not eligible:
            raise InvalidCouponError("Coupon does not apply to items in your cart.")
    return True


def calculate_discount(coupon, subtotal: Decimal) -> Decimal:
    if coupon.discount_type == coupon.DiscountType.PERCENTAGE:
        discount = subtotal * (coupon.discount_value / Decimal(100))
    else:
        discount = coupon.discount_value
    return min(discount, subtotal)
