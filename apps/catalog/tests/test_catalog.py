"""Phase 17 — catalog: search, filtering, ordering, pagination."""
from decimal import Decimal

import pytest
from rest_framework.test import APIClient

from apps.catalog.models import Brand, Category, Product, ProductVariant

pytestmark = pytest.mark.django_db


@pytest.fixture
def sample_products():
    cat_shoes = Category.objects.create(name="Shoes")
    cat_shirts = Category.objects.create(name="Shirts")
    brand_a = Brand.objects.create(name="AlphaWear")
    brand_b = Brand.objects.create(name="BetaWear")

    p1 = Product.objects.create(
        name="Running Shoe", category=cat_shoes, brand=brand_a,
        base_price=Decimal("50.00"), status=Product.Status.ACTIVE,
    )
    ProductVariant.objects.create(product=p1, sku="RUN-42-BLK", size="42", color="Black")

    p2 = Product.objects.create(
        name="Formal Shirt", category=cat_shirts, brand=brand_b,
        base_price=Decimal("35.00"), status=Product.Status.ACTIVE,
    )
    ProductVariant.objects.create(product=p2, sku="SHIRT-M-WHT", size="M", color="White")

    p3 = Product.objects.create(
        name="Draft Product", category=cat_shirts, brand=brand_b,
        base_price=Decimal("99.00"), status=Product.Status.DRAFT,  # not active — excluded
    )
    return p1, p2, p3


def test_only_active_products_are_listed(sample_products):
    p1, p2, p3 = sample_products
    client = APIClient()
    resp = client.get("/api/catalog/products/")
    names = [item["name"] for item in resp.data["results"]]
    assert p1.name in names
    assert p2.name in names
    assert p3.name not in names  # draft excluded


def test_filter_by_category(sample_products):
    p1, p2, _ = sample_products
    client = APIClient()
    resp = client.get(f"/api/catalog/products/?category={p1.category.slug}")
    names = [item["name"] for item in resp.data["results"]]
    assert p1.name in names
    assert p2.name not in names


def test_filter_by_price_range(sample_products):
    client = APIClient()
    resp = client.get("/api/catalog/products/?min_price=40&max_price=60")
    names = [item["name"] for item in resp.data["results"]]
    assert "Running Shoe" in names
    assert "Formal Shirt" not in names


def test_search_by_name(sample_products):
    client = APIClient()
    resp = client.get("/api/catalog/products/?search=Shirt")
    names = [item["name"] for item in resp.data["results"]]
    assert "Formal Shirt" in names
    assert "Running Shoe" not in names


def test_ordering_by_price(sample_products):
    client = APIClient()
    resp = client.get("/api/catalog/products/?ordering=base_price")
    prices = [float(item["base_price"]) for item in resp.data["results"]]
    assert prices == sorted(prices)


def test_product_detail_by_slug(sample_products):
    p1, _, _ = sample_products
    client = APIClient()
    resp = client.get(f"/api/catalog/products/{p1.slug}/")
    assert resp.status_code == 200
    assert resp.data["name"] == p1.name
    assert len(resp.data["variants"]) == 1
