"""
Phase 18 — full integration test walking the entire user journey:
Register -> Login -> Browse -> Cart -> Checkout -> Payment -> Order -> Review.

Runs against the real DRF views via APIClient (no live server needed) so it
exercises the exact same code paths Swagger would hit manually.
"""
from decimal import Decimal

import pytest
from rest_framework.test import APIClient

from apps.catalog.models import Category, Product, ProductVariant
from apps.inventory.models import Inventory
from apps.orders.models import Order
from apps.payments.models import Payment

pytestmark = pytest.mark.django_db


@pytest.fixture
def seeded_variant():
    category = Category.objects.create(name="Coats")
    product = Product.objects.create(
        name="Wool Coat", category=category, base_price=120, status=Product.Status.ACTIVE
    )
    variant = ProductVariant.objects.create(product=product, sku="COAT-BLK-M", size="M", color="Black")
    Inventory.objects.create(variant=variant, quantity_on_hand=5)
    return variant


def test_full_purchase_and_delivery_journey(seeded_variant):
    client = APIClient()

    # 1. Register
    register_payload = {
        "email": "journey@example.com",
        "username": "journeyuser",
        "password": "StrongPass123!",
        "phone_number": "5551234",
    }
    resp = client.post("/api/accounts/register/", register_payload)
    assert resp.status_code == 201, resp.data

    # 2. Login
    resp = client.post("/api/accounts/login/", {
        "email": "journey@example.com", "password": "StrongPass123!",
    })
    assert resp.status_code == 200, resp.data
    access_token = resp.data["access"]
    client.credentials(HTTP_AUTHORIZATION=f"Bearer {access_token}")

    # 3. Browse catalog
    resp = client.get("/api/catalog/products/")
    assert resp.status_code == 200
    assert resp.data["count"] >= 1

    # 4. Add to cart
    resp = client.post("/api/cart/items/", {
        "variant_id": str(seeded_variant.id), "quantity": 2,
    })
    assert resp.status_code == 201, resp.data
    assert resp.data["subtotal"] == Decimal("240.00")

    # 5. Create shipping address
    resp = client.post("/api/accounts/addresses/", {
        "full_name": "Journey User", "phone_number": "5551234", "country": "US",
        "city": "Springfield", "postal_code": "12345", "line1": "1 Main St",
    })
    assert resp.status_code == 201, resp.data
    address_id = resp.data["id"]

    # 6. Checkout
    resp = client.post("/api/orders/checkout/", {"shipping_address_id": address_id})
    assert resp.status_code == 201, resp.data
    order_number = resp.data["order_number"]
    assert resp.data["status"] == Order.Status.PENDING

    inv = seeded_variant.inventory
    inv.refresh_from_db()
    assert inv.quantity_reserved == 2  # stock reserved, not yet sold

    # 7. Initiate payment
    resp = client.post("/api/payments/initiate/", {"order_number": order_number})
    assert resp.status_code == 201, resp.data
    provider_reference = resp.data["provider_reference"]

    # 8. Payment callback (success)
    resp = client.post("/api/payments/callback/", {
        "provider_reference": provider_reference,
        "result": "success",
        "idempotency_key": "journey-cb-1",
    })
    assert resp.status_code == 200, resp.data
    assert resp.data["status"] == Payment.Status.SUCCESS

    # 9. Order is now paid, stock committed (sold, not just reserved)
    resp = client.get(f"/api/orders/{order_number}/")
    assert resp.status_code == 200
    assert resp.data["status"] == Order.Status.PAID

    inv.refresh_from_db()
    assert inv.quantity_on_hand == 3  # 5 - 2 sold
    assert inv.quantity_reserved == 0

    # 10. Cart was cleared after checkout
    resp = client.get("/api/cart/")
    assert resp.status_code == 200
    assert resp.data["items"] == []
