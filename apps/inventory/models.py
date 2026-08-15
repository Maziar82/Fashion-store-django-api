import uuid

from django.db import models
from django.db.models import F


class Inventory(models.Model):
    """One-to-one with ProductVariant. All mutations must go through the
    service functions below, inside a transaction with select_for_update."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    variant = models.OneToOneField(
        "catalog.ProductVariant", on_delete=models.CASCADE, related_name="inventory"
    )
    quantity_on_hand = models.PositiveIntegerField(default=0)
    quantity_reserved = models.PositiveIntegerField(default=0)
    updated_at = models.DateTimeField(auto_now=True)

    @property
    def quantity_available(self):
        return max(self.quantity_on_hand - self.quantity_reserved, 0)

    def __str__(self):
        return f"{self.variant.sku}: {self.quantity_available} available"


class StockMovement(models.Model):
    """Audit trail for every stock change (restock, reservation, release, sale, refund)."""

    class Reason(models.TextChoices):
        RESTOCK = "restock", "Restock"
        RESERVE = "reserve", "Reserve (checkout)"
        RELEASE = "release", "Release (cancel/expire)"
        SALE = "sale", "Sale (order paid)"
        REFUND_RESTOCK = "refund_restock", "Refund restock"
        ADJUSTMENT = "adjustment", "Manual adjustment"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    variant = models.ForeignKey("catalog.ProductVariant", on_delete=models.CASCADE, related_name="stock_movements")
    reason = models.CharField(max_length=20, choices=Reason.choices)
    quantity_delta = models.IntegerField(help_text="Positive or negative change to quantity_on_hand")
    reference = models.CharField(max_length=255, blank=True, help_text="Order/Payment id or note")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [models.Index(fields=["variant", "created_at"])]
