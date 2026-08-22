"""
Regression test for the admin-panel product/variant creation flow. Catches
the bug where ProductListSerializer's read-only category/brand fields were
being reused for POST, silently dropping category/brand on create.
"""
from decimal import Decimal

import pytest
from rest_framework.test import APIClient

from apps.catalog.models import Category, Product, ProductVariant
from apps.inventory.models import Inventory

pytestmark = pytest.mark.django_db


@pytest.fixture
def staff_client(create_user):
    user = create_user(email="staff@example.com")
    user.role = "staff"
    user.is_staff = True
    user.save(update_fields=["role", "is_staff"])
    client = APIClient()
    client.force_authenticate(user=user)
    return client


def test_staff_can_create_product_with_category(staff_client):
    category = Category.objects.create(name="Outerwear")
    response = staff_client.post("/api/catalog/products/", {
        "name": "Wool Overcoat",
        "category": str(category.id),
        "base_price": "180.00",
        "status": "active",
    })
    assert response.status_code == 201, response.data
    product = Product.objects.get(id=response.data["id"])
    assert product.category_id == category.id
    assert product.status == "active"


def test_staff_can_create_variant_with_initial_stock(staff_client):
    category = Category.objects.create(name="Knitwear")
    product = Product.objects.create(
        name="Cable Knit Sweater", category=category, base_price=Decimal("70.00"),
        status=Product.Status.ACTIVE,
    )
    response = staff_client.post("/api/catalog/variants/", {
        "product": str(product.id), "sku": "SWTR-M-NVY",
        "size": "M", "color": "Navy", "initial_stock": 12,
    })
    assert response.status_code == 201, response.data
    variant = ProductVariant.objects.get(id=response.data["id"])
    inventory = Inventory.objects.get(variant=variant)
    assert inventory.quantity_on_hand == 12
