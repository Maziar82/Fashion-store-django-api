import uuid

from django.conf import settings
from django.db import models


class WishlistItem(models.Model):
    """
    One row per (user, product). Unique together prevents duplicates
    (Phase 9: "prevent duplicates").
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="wishlist_items")
    product = models.ForeignKey("catalog.Product", on_delete=models.CASCADE, related_name="wishlisted_by")
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("user", "product")
        indexes = [models.Index(fields=["user"])]
        ordering = ["-added_at"]

    def __str__(self):
        return f"{self.user} ♥ {self.product}"
