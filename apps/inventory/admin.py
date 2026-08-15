from django.contrib import admin

from .models import Inventory, StockMovement


@admin.register(Inventory)
class InventoryAdmin(admin.ModelAdmin):
    list_display = ("variant", "quantity_on_hand", "quantity_reserved", "quantity_available")
    search_fields = ("variant__sku",)


@admin.register(StockMovement)
class StockMovementAdmin(admin.ModelAdmin):
    list_display = ("variant", "reason", "quantity_delta", "created_at")
    list_filter = ("reason",)
