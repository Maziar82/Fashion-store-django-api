from rest_framework import serializers

from .models import Brand, Category, Product, ProductImage, ProductVariant


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ["id", "name", "slug", "parent", "is_active"]


class BrandSerializer(serializers.ModelSerializer):
    class Meta:
        model = Brand
        fields = ["id", "name", "slug", "is_active"]


class ProductImageSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProductImage
        fields = ["id", "image", "alt_text", "is_primary", "ordering", "variant"]


class ProductVariantSerializer(serializers.ModelSerializer):
    price = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)
    stock = serializers.SerializerMethodField()

    class Meta:
        model = ProductVariant
        fields = ["id", "sku", "size", "color", "price", "is_active", "stock"]

    def get_stock(self, obj):
        inv = getattr(obj, "inventory", None)
        return inv.quantity_available if inv else 0


class ProductWriteSerializer(serializers.ModelSerializer):
    """
    Used for POST/PATCH from the admin panel. Kept separate from
    ProductListSerializer, whose category/brand fields are intentionally
    read-only (slug output for the storefront) — reusing it for writes
    would silently drop category/brand on create.
    """

    class Meta:
        model = Product
        fields = [
            "id", "name", "slug", "description", "category", "brand",
            "base_price", "status",
        ]
        read_only_fields = ["id", "slug"]


class ProductVariantWriteSerializer(serializers.ModelSerializer):
    initial_stock = serializers.IntegerField(write_only=True, required=False, default=0, min_value=0)

    class Meta:
        model = ProductVariant
        fields = ["id", "product", "sku", "size", "color", "price_override", "is_active", "initial_stock"]
        read_only_fields = ["id"]

    def create(self, validated_data):
        from apps.inventory.models import Inventory

        initial_stock = validated_data.pop("initial_stock", 0)
        variant = super().create(validated_data)
        Inventory.objects.create(variant=variant, quantity_on_hand=initial_stock)
        return variant


class ProductListSerializer(serializers.ModelSerializer):
    category = serializers.SlugRelatedField(slug_field="slug", read_only=True)
    brand = serializers.SlugRelatedField(slug_field="slug", read_only=True)
    primary_image = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = [
            "id", "name", "slug", "category", "brand", "base_price",
            "average_rating", "review_count", "primary_image",
        ]

    def get_primary_image(self, obj):
        # Phase 20 — use the already-prefetched images (obj.images.all() hits
        # the prefetch cache); calling .filter() here would bypass it and
        # issue a fresh query per product, reintroducing N+1.
        images = list(obj.images.all())
        primary = next((img for img in images if img.is_primary), None)
        img = primary or (images[0] if images else None)
        return img.image.url if img else None


class ProductDetailSerializer(serializers.ModelSerializer):
    category = CategorySerializer(read_only=True)
    brand = BrandSerializer(read_only=True)
    variants = ProductVariantSerializer(many=True, read_only=True)
    images = ProductImageSerializer(many=True, read_only=True)

    class Meta:
        model = Product
        fields = [
            "id", "name", "slug", "description", "category", "brand",
            "base_price", "status", "average_rating", "review_count",
            "variants", "images", "created_at", "updated_at",
        ]
