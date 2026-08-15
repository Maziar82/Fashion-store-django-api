"""
Phase 17 — inventory concurrency & correctness tests.
"""
import pytest
from django.utils import timezone

from apps.catalog.models import Brand, Category, Product, ProductVariant
from apps.inventory.models import Inventory
from apps.inventory.services import (
    InsufficientStockError,
    commit_sale,
    reserve_stock,
    restock,
)

pytestmark = pytest.mark.django_db


@pytest.fixture
def variant():
    category = Category.objects.create(name="T-Shirts")
    brand = Brand.objects.create(name="Acme")
    product = Product.objects.create(
        name="Classic Tee", category=category, brand=brand,
        base_price=20, status=Product.Status.ACTIVE,
    )
    v = ProductVariant.objects.create(product=product, sku="TEE-BLK-M", size="M", color="Black")
    Inventory.objects.create(variant=v, quantity_on_hand=5, quantity_reserved=0)
    return v


def test_reserve_stock_reduces_availability(variant):
    reserve_stock(variant, 2, reference="order-1")
    inv = Inventory.objects.get(variant=variant)
    assert inv.quantity_available == 3
    assert inv.quantity_reserved == 2


def test_reserve_stock_fails_when_insufficient(variant):
    with pytest.raises(InsufficientStockError):
        reserve_stock(variant, 100, reference="order-2")


def test_commit_sale_deducts_on_hand(variant):
    reserve_stock(variant, 2, reference="order-3")
    commit_sale(variant, 2, reference="order-3")
    inv = Inventory.objects.get(variant=variant)
    assert inv.quantity_on_hand == 3
    assert inv.quantity_reserved == 0


def test_restock_increases_on_hand(variant):
    restock(variant, 10, reference="po-1")
    inv = Inventory.objects.get(variant=variant)
    assert inv.quantity_on_hand == 15


def test_double_reservation_cannot_oversell(variant):
    # Simulates two near-simultaneous checkouts for the last units (Phase 26).
    reserve_stock(variant, 3, reference="order-a")
    with pytest.raises(InsufficientStockError):
        reserve_stock(variant, 3, reference="order-b")
