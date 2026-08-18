"""Phase 17 — cart: add/update/remove/clear, server-side pricing."""
from decimal import Decimal

import pytest
from rest_framework.test import APIClient

from apps.catalog.models import Category, Product, ProductVariant
from apps.inventory.models import Inventory

pytestmark = pytest.mark.django_db


@pytest.fixture
def variant():
    category = Category.objects.create(name="Socks")
    product = Product.objects.create(
        name="Wool Socks", category=category, base_price=Decimal("12.00"),
        status=Product.Status.ACTIVE,
    )
    v = ProductVariant.objects.create(product=product, sku="SOCK-M-GRY", size="M", color="Grey")
    Inventory.objects.create(variant=v, quantity_on_hand=10)
    return v


@pytest.fixture
def auth_client(create_user):
    user = create_user()
    client = APIClient()
    client.force_authenticate(user=user)
    return client, user


def test_add_item_to_cart(auth_client, variant):
    client, _ = auth_client
    resp = client.post("/api/cart/items/", {"variant_id": str(variant.id), "quantity": 3})
    assert resp.status_code == 201
    assert len(resp.data["items"]) == 1
    assert resp.data["items"][0]["quantity"] == 3


def test_adding_same_variant_twice_increments_quantity(auth_client, variant):
    client, _ = auth_client
    client.post("/api/cart/items/", {"variant_id": str(variant.id), "quantity": 1})
    resp = client.post("/api/cart/items/", {"variant_id": str(variant.id), "quantity": 2})
    assert len(resp.data["items"]) == 1
    assert resp.data["items"][0]["quantity"] == 3


def test_update_item_quantity(auth_client, variant):
    client, _ = auth_client
    resp = client.post("/api/cart/items/", {"variant_id": str(variant.id), "quantity": 1})
    item_id = resp.data["items"][0]["id"]
    resp = client.patch(f"/api/cart/items/{item_id}/", {"quantity": 5})
    assert resp.status_code == 200
    assert resp.data["items"][0]["quantity"] == 5


def test_update_quantity_below_one_is_rejected(auth_client, variant):
    client, _ = auth_client
    resp = client.post("/api/cart/items/", {"variant_id": str(variant.id), "quantity": 1})
    item_id = resp.data["items"][0]["id"]
    resp = client.patch(f"/api/cart/items/{item_id}/", {"quantity": 0})
    assert resp.status_code == 400


def test_remove_item_from_cart(auth_client, variant):
    client, _ = auth_client
    resp = client.post("/api/cart/items/", {"variant_id": str(variant.id), "quantity": 1})
    item_id = resp.data["items"][0]["id"]
    resp = client.delete(f"/api/cart/items/{item_id}/")
    assert resp.status_code == 200
    assert resp.data["items"] == []


def test_clear_cart(auth_client, variant):
    client, _ = auth_client
    client.post("/api/cart/items/", {"variant_id": str(variant.id), "quantity": 2})
    resp = client.post("/api/cart/clear/")
    assert resp.status_code == 200
    assert resp.data["items"] == []


def test_cart_total_is_computed_server_side_not_from_client(auth_client, variant):
    client, _ = auth_client
    resp = client.post("/api/cart/items/", {"variant_id": str(variant.id), "quantity": 2})
    # 2 x 12.00 = 24.00 — server-computed regardless of any client input.
    assert Decimal(str(resp.data["subtotal"])) == Decimal("24.00")
    assert Decimal(str(resp.data["total"])) == Decimal("24.00")


def test_cart_requires_authentication():
    client = APIClient()
    resp = client.get("/api/cart/")
    assert resp.status_code == 401
