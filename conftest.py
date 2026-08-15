import pytest
from rest_framework.test import APIClient


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def create_user(db, django_user_model):
    def _create(email="user@example.com", password="StrongPass123!", **kwargs):
        return django_user_model.objects.create_user(
            username=email.split("@")[0], email=email, password=password, **kwargs
        )
    return _create
