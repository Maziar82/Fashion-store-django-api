"""Phase 19 — security review: permission enforcement and upload validation."""
import io

import pytest
from django.core.exceptions import ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APIClient

from apps.catalog.models import Category
from apps.catalog.validators import validate_image_file

pytestmark = pytest.mark.django_db


def test_non_staff_user_cannot_create_product(create_user):
    user = create_user()
    client = APIClient()
    client.force_authenticate(user=user)
    category = Category.objects.create(name="Belts")

    response = client.post("/api/catalog/products/", {
        "name": "Leather Belt", "category": str(category.id), "base_price": "29.99",
    })
    # Only staff/admin may write to the catalog (IsStaffOrAdmin on POST).
    assert response.status_code == 403


def test_anonymous_user_can_read_catalog():
    client = APIClient()
    response = client.get("/api/catalog/products/")
    assert response.status_code == 200


def test_image_validator_rejects_oversized_file(settings):
    settings.MAX_UPLOAD_IMAGE_SIZE_BYTES = 100  # tiny cap for the test
    fake_file = SimpleUploadedFile("big.jpg", b"x" * 200, content_type="image/jpeg")
    with pytest.raises(ValidationError):
        validate_image_file(fake_file)


def test_image_validator_rejects_non_image_content_type():
    fake_file = SimpleUploadedFile("not-an-image.exe", b"MZ\x90\x00", content_type="application/octet-stream")
    with pytest.raises(ValidationError):
        validate_image_file(fake_file)


def test_image_validator_rejects_file_that_is_not_really_an_image():
    # Correct content-type header, but the bytes are not a decodable image
    # (defends against a renamed .txt masquerading as .jpg).
    fake_file = SimpleUploadedFile("fake.jpg", b"not actually image data", content_type="image/jpeg")
    with pytest.raises(ValidationError):
        validate_image_file(fake_file)
