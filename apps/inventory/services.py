"""
Phase 7 — concurrency-safe inventory operations.
All functions must be called within an atomic transaction by the caller
(e.g. checkout service) and use select_for_update to lock the row.
"""
from django.db import transaction
from django.core.exceptions import ValidationError

from .models import Inventory, StockMovement


class InsufficientStockError(ValidationError):
    pass


@transaction.atomic
def reserve_stock(variant, quantity: int, reference: str = ""):
    inventory = Inventory.objects.select_for_update().get(variant=variant)
    if inventory.quantity_available < quantity:
        raise InsufficientStockError(f"Insufficient stock for {variant.sku}")
    inventory.quantity_reserved += quantity
    inventory.save(update_fields=["quantity_reserved", "updated_at"])
    StockMovement.objects.create(
        variant=variant, reason=StockMovement.Reason.RESERVE,
        quantity_delta=-quantity, reference=reference,
    )
    return inventory


@transaction.atomic
def release_stock(variant, quantity: int, reference: str = ""):
    inventory = Inventory.objects.select_for_update().get(variant=variant)
    inventory.quantity_reserved = max(inventory.quantity_reserved - quantity, 0)
    inventory.save(update_fields=["quantity_reserved", "updated_at"])
    StockMovement.objects.create(
        variant=variant, reason=StockMovement.Reason.RELEASE,
        quantity_delta=quantity, reference=reference,
    )
    return inventory


@transaction.atomic
def commit_sale(variant, quantity: int, reference: str = ""):
    """Called when payment succeeds: converts a reservation into a permanent deduction."""
    inventory = Inventory.objects.select_for_update().get(variant=variant)
    inventory.quantity_on_hand = max(inventory.quantity_on_hand - quantity, 0)
    inventory.quantity_reserved = max(inventory.quantity_reserved - quantity, 0)
    inventory.save(update_fields=["quantity_on_hand", "quantity_reserved", "updated_at"])
    StockMovement.objects.create(
        variant=variant, reason=StockMovement.Reason.SALE,
        quantity_delta=-quantity, reference=reference,
    )
    return inventory


@transaction.atomic
def restock(variant, quantity: int, reference: str = ""):
    inventory, _ = Inventory.objects.select_for_update().get_or_create(variant=variant)
    inventory.quantity_on_hand += quantity
    inventory.save(update_fields=["quantity_on_hand", "updated_at"])
    StockMovement.objects.create(
        variant=variant, reason=StockMovement.Reason.RESTOCK,
        quantity_delta=quantity, reference=reference,
    )
    return inventory
