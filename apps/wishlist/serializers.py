from rest_framework import serializers

from apps.catalog.models import Product

from .models import WishlistItem


class WishlistItemSerializer(serializers.ModelSerializer):
    product_id = serializers.PrimaryKeyRelatedField(
        source="product", queryset=Product.objects.filter(status=Product.Status.ACTIVE), write_only=True
    )
    product_name = serializers.CharField(source="product.name", read_only=True)
    product_slug = serializers.CharField(source="product.slug", read_only=True)
    base_price = serializers.DecimalField(source="product.base_price", max_digits=10, decimal_places=2, read_only=True)
    primary_image = serializers.SerializerMethodField()

    class Meta:
        model = WishlistItem
        fields = ["id", "product_id", "product_name", "product_slug", "base_price", "primary_image", "added_at"]

    def get_primary_image(self, obj):
        img = obj.product.images.filter(is_primary=True).first() or obj.product.images.first()
        return img.image.url if img else None

    def validate(self, attrs):
        request = self.context["request"]
        product = attrs["product"]
        if WishlistItem.objects.filter(user=request.user, product=product).exists():
            raise serializers.ValidationError("This product is already in your wishlist.")
        return attrs
