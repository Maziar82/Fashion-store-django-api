"""Phase 9 — wishlist add/remove/list, no duplicates."""
import pytest
from rest_framework.test import APIClient

from apps.catalog.models import Category, Product
from apps.wishlist.models import WishlistItem

pytestmark = pytest.mark.django_db


@pytest.fixture
def product():
    category = Category.objects.create(name="Hats")
    return Product.objects.create(
        name="Bucket Hat", category=category, base_price=15, status=Product.Status.ACTIVE
    )


@pytest.fixture
def auth_client(create_user):
    user = create_user()
    client = APIClient()
    client.force_authenticate(user=user)
    return client, user


def test_add_to_wishlist(auth_client, product):
    client, user = auth_client
    response = client.post("/api/wishlist/", {"product_id": str(product.id)})
    assert response.status_code == 201
    assert WishlistItem.objects.filter(user=user, product=product).exists()


def test_duplicate_add_is_rejected(auth_client, product):
    client, user = auth_client
    client.post("/api/wishlist/", {"product_id": str(product.id)})
    response = client.post("/api/wishlist/", {"product_id": str(product.id)})
    assert response.status_code == 400
    assert WishlistItem.objects.filter(user=user, product=product).count() == 1


def test_list_wishlist(auth_client, product):
    client, user = auth_client
    client.post("/api/wishlist/", {"product_id": str(product.id)})
    response = client.get("/api/wishlist/")
    assert response.status_code == 200
    assert len(response.data["results"]) == 1


def test_remove_from_wishlist(auth_client, product):
    client, user = auth_client
    item = WishlistItem.objects.create(user=user, product=product)
    response = client.delete(f"/api/wishlist/{item.id}/")
    assert response.status_code == 204
    assert not WishlistItem.objects.filter(id=item.id).exists()


def test_wishlist_requires_authentication(product):
    client = APIClient()
    response = client.get("/api/wishlist/")
    assert response.status_code == 401
