"""
Phase 20 — regression tests: cart/catalog responses must not issue N+1
queries as items grow. Locks in the select_related/prefetch_related fixes
in apps.cart.views._serialize_cart and apps.catalog.serializers.
"""
from decimal import Decimal

import pytest
from rest_framework.test import APIClient

from apps.catalog.models import Category, Product, ProductVariant

pytestmark = pytest.mark.django_db


@pytest.fixture
def auth_client(create_user):
    user = create_user()
    client = APIClient()
    client.force_authenticate(user=user)
    return client


def _create_variant(n):
    category = Category.objects.create(name=f"Cat{n}")
    product = Product.objects.create(
        name=f"Product {n}", category=category, base_price=Decimal("10.00"), status=Product.Status.ACTIVE
    )
    return ProductVariant.objects.create(product=product, sku=f"SKU-{n}", size="M", color="Blue")


def test_cart_response_query_count_does_not_scale_with_item_count(auth_client, django_assert_max_num_queries):
    variants = [_create_variant(i) for i in range(5)]
    for v in variants:
        auth_client.post("/api/cart/items/", {"variant_id": str(v.id), "quantity": 1})

    # Fixed upper bound regardless of item count — if this regresses to N+1,
    # adding more items would blow past it.
    with django_assert_max_num_queries(10):
        response = auth_client.get("/api/cart/")
    assert response.status_code == 200
    assert len(response.data["items"]) == 5


def test_product_list_query_count_does_not_scale_with_product_count(auth_client, django_assert_max_num_queries):
    for i in range(6):
        _create_variant(i)

    with django_assert_max_num_queries(10):
        response = auth_client.get("/api/catalog/products/")
    assert response.status_code == 200
    assert response.data["count"] == 6
