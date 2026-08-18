"""Phase 17 — coupons: discount calc, expiry, min order, usage limits."""
from datetime import timedelta
from decimal import Decimal

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from apps.catalog.models import Category, Product, ProductVariant
from apps.inventory.models import Inventory
from apps.promotions.models import Coupon
from apps.promotions.services import (
    InvalidCouponError,
    calculate_discount,
    validate_coupon,
)

pytestmark = pytest.mark.django_db


@pytest.fixture
def variant():
    category = Category.objects.create(name="Scarves")
    product = Product.objects.create(
        name="Silk Scarf", category=category, base_price=Decimal("40.00"), status=Product.Status.ACTIVE
    )
    v = ProductVariant.objects.create(product=product, sku="SCARF-OS-RED", size="OS", color="Red")
    Inventory.objects.create(variant=v, quantity_on_hand=10)
    return v


@pytest.fixture
def percentage_coupon():
    return Coupon.objects.create(
        code="SAVE20", discount_type=Coupon.DiscountType.PERCENTAGE, discount_value=Decimal("20"),
        minimum_order_amount=Decimal("0"), valid_from=timezone.now() - timedelta(days=1),
        valid_until=timezone.now() + timedelta(days=1), is_active=True,
    )


def test_percentage_discount_calculation(percentage_coupon):
    discount = calculate_discount(percentage_coupon, Decimal("100.00"))
    assert discount == Decimal("20.00")


def test_fixed_discount_calculation():
    coupon = Coupon.objects.create(
        code="FLAT10", discount_type=Coupon.DiscountType.FIXED, discount_value=Decimal("10"),
        valid_from=timezone.now() - timedelta(days=1), valid_until=timezone.now() + timedelta(days=1),
    )
    assert calculate_discount(coupon, Decimal("50.00")) == Decimal("10.00")


def test_fixed_discount_cannot_exceed_subtotal():
    coupon = Coupon.objects.create(
        code="FLAT100", discount_type=Coupon.DiscountType.FIXED, discount_value=Decimal("100"),
        valid_from=timezone.now() - timedelta(days=1), valid_until=timezone.now() + timedelta(days=1),
    )
    assert calculate_discount(coupon, Decimal("30.00")) == Decimal("30.00")


def test_expired_coupon_is_rejected(create_user):
    user = create_user()
    coupon = Coupon.objects.create(
        code="OLD10", discount_type=Coupon.DiscountType.PERCENTAGE, discount_value=Decimal("10"),
        valid_from=timezone.now() - timedelta(days=10), valid_until=timezone.now() - timedelta(days=1),
    )
    with pytest.raises(InvalidCouponError):
        validate_coupon(coupon, user, Decimal("100.00"))


def test_coupon_below_minimum_order_is_rejected(create_user):
    user = create_user()
    coupon = Coupon.objects.create(
        code="MIN50", discount_type=Coupon.DiscountType.PERCENTAGE, discount_value=Decimal("10"),
        minimum_order_amount=Decimal("50.00"),
        valid_from=timezone.now() - timedelta(days=1), valid_until=timezone.now() + timedelta(days=1),
    )
    with pytest.raises(InvalidCouponError):
        validate_coupon(coupon, user, Decimal("30.00"))


def test_apply_coupon_via_api(create_user, variant, percentage_coupon):
    user = create_user()
    client = APIClient()
    client.force_authenticate(user=user)

    client.post("/api/cart/items/", {"variant_id": str(variant.id), "quantity": 1})
    resp = client.post("/api/promotions/apply-coupon/", {"code": "SAVE20"})
    assert resp.status_code == 200
    # 40.00 subtotal - 20% = 32.00
    assert Decimal(str(resp.data["total"])) == Decimal("32.00")


def test_apply_invalid_coupon_code_via_api(create_user, variant):
    user = create_user()
    client = APIClient()
    client.force_authenticate(user=user)
    client.post("/api/cart/items/", {"variant_id": str(variant.id), "quantity": 1})

    resp = client.post("/api/promotions/apply-coupon/", {"code": "DOES-NOT-EXIST"})
    assert resp.status_code == 400
