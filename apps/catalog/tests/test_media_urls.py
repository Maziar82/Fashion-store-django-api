"""
Regression test for a real bug: MEDIA_URL without a leading slash
("media/" instead of "/media/") made DRF's request.build_absolute_uri()
resolve image URLs relative to the current request path instead of the
site root — e.g. "/api/catalog/media/..." instead of "/media/...".
"""
from decimal import Decimal

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.test import APIClient

from apps.catalog.models import Category, Product, ProductImage, ProductVariant

pytestmark = pytest.mark.django_db


def _tiny_jpeg_bytes():
    from io import BytesIO

    from PIL import Image

    buf = BytesIO()
    Image.new("RGB", (10, 10), color="red").save(buf, format="JPEG")
    return buf.getvalue()


def test_product_image_url_is_rooted_at_domain_not_request_path():
    category = Category.objects.create(name="Hats")
    product = Product.objects.create(
        name="Bucket Hat", category=category, base_price=Decimal("15.00"),
        status=Product.Status.ACTIVE,
    )
    ProductVariant.objects.create(product=product, sku="HAT-OS", size="OS", color="Tan")
    image_file = SimpleUploadedFile("hat.jpg", _tiny_jpeg_bytes(), content_type="image/jpeg")
    ProductImage.objects.create(product=product, image=image_file, is_primary=True)

    client = APIClient()
    response = client.get(f"/api/catalog/products/{product.slug}/")
    assert response.status_code == 200

    image_url = response.data["images"][0]["image"]
    # Must be rooted at the domain's /media/, never nested under the
    # request's own path (e.g. not /api/catalog/media/...).
    assert image_url.startswith("http://testserver/media/")
