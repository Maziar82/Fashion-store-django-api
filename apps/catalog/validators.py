"""
Phase 19 — upload validation. Restrict product image uploads to real,
size-capped image files so the media pipeline can't be used to smuggle
arbitrary/executable content.
"""
from django.conf import settings
from django.core.exceptions import ValidationError

ALLOWED_IMAGE_CONTENT_TYPES = {"image/jpeg", "image/png", "image/webp"}


def validate_image_file(file):
    max_size = getattr(settings, "MAX_UPLOAD_IMAGE_SIZE_BYTES", 5 * 1024 * 1024)
    if file.size > max_size:
        raise ValidationError(f"Image file too large (max {max_size // (1024 * 1024)} MB).")

    content_type = getattr(file, "content_type", None)
    if content_type and content_type not in ALLOWED_IMAGE_CONTENT_TYPES:
        raise ValidationError("Unsupported image type. Use JPEG, PNG, or WebP.")

    # Verify the file is actually a valid, decodable image (defends against a
    # renamed non-image file passing the content-type/extension check alone).
    try:
        from PIL import Image
        file.seek(0)
        Image.open(file).verify()
        file.seek(0)
    except Exception as exc:
        raise ValidationError("File is not a valid image.") from exc
