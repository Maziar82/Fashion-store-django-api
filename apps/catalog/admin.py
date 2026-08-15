from django.contrib import admin

from .models import Brand, Category, Product, ProductImage, ProductVariant


class ProductVariantInline(admin.TabularInline):
    model = ProductVariant
    extra = 1


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 1


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("name", "category", "brand", "base_price", "status")
    list_filter = ("status", "category", "brand")
    search_fields = ("name",)
    inlines = [ProductVariantInline, ProductImageInline]


admin.site.register(Category)
admin.site.register(Brand)
