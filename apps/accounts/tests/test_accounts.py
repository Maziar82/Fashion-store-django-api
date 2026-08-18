"""Phase 17 — accounts: register, login, me, addresses, object permissions."""
import pytest
from rest_framework.test import APIClient

from apps.accounts.models import Address

pytestmark = pytest.mark.django_db


def test_register_creates_user():
    client = APIClient()
    resp = client.post("/api/accounts/register/", {
        "email": "newuser@example.com", "username": "newuser", "password": "StrongPass123!",
    })
    assert resp.status_code == 201
    assert resp.data["email"] == "newuser@example.com"
    assert "password" not in resp.data  # never leak the password back


def test_register_rejects_weak_password():
    client = APIClient()
    resp = client.post("/api/accounts/register/", {
        "email": "weak@example.com", "username": "weakuser", "password": "123",
    })
    assert resp.status_code == 400


def test_login_returns_jwt_pair(create_user):
    create_user(email="loginuser@example.com", password="StrongPass123!")
    client = APIClient()
    resp = client.post("/api/accounts/login/", {
        "email": "loginuser@example.com", "password": "StrongPass123!",
    })
    assert resp.status_code == 200
    assert "access" in resp.data and "refresh" in resp.data


def test_login_rejects_wrong_password(create_user):
    create_user(email="loginuser2@example.com", password="StrongPass123!")
    client = APIClient()
    resp = client.post("/api/accounts/login/", {
        "email": "loginuser2@example.com", "password": "wrong-password",
    })
    assert resp.status_code == 401


def test_me_endpoint_requires_authentication():
    client = APIClient()
    resp = client.get("/api/accounts/me/")
    assert resp.status_code == 401


def test_me_endpoint_returns_own_profile(create_user):
    user = create_user(email="meuser@example.com")
    client = APIClient()
    client.force_authenticate(user=user)
    resp = client.get("/api/accounts/me/")
    assert resp.status_code == 200
    assert resp.data["email"] == "meuser@example.com"


def test_user_can_only_see_own_addresses(create_user):
    user_a = create_user(email="a@example.com")
    user_b = create_user(email="b@example.com")
    Address.objects.create(
        user=user_a, full_name="A", phone_number="1", country="X", city="Y", postal_code="1", line1="S1",
    )
    Address.objects.create(
        user=user_b, full_name="B", phone_number="2", country="X", city="Y", postal_code="2", line1="S2",
    )

    client = APIClient()
    client.force_authenticate(user=user_a)
    resp = client.get("/api/accounts/addresses/")
    assert resp.status_code == 200
    assert len(resp.data["results"]) == 1
    assert resp.data["results"][0]["full_name"] == "A"


def test_user_cannot_access_another_users_address_detail(create_user):
    user_a = create_user(email="a2@example.com")
    user_b = create_user(email="b2@example.com")
    address_b = Address.objects.create(
        user=user_b, full_name="B", phone_number="2", country="X", city="Y", postal_code="2", line1="S2",
    )

    client = APIClient()
    client.force_authenticate(user=user_a)
    resp = client.get(f"/api/accounts/addresses/{address_b.id}/")
    assert resp.status_code == 404  # filtered out of user_a's queryset entirely
