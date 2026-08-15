from rest_framework import serializers

from apps.catalog.models import ProductVariant

from .models import Cart, CartItem


class CartItemSerializer(serializers.ModelSerializer):
    variant_id = serializers.PrimaryKeyRelatedField(
        source="variant", queryset=ProductVariant.objects.filter(is_active=True), write_only=True
    )
    product_name = serializers.CharField(source="variant.product.name", read_only=True)
    sku = serializers.CharField(source="variant.sku", read_only=True)
    unit_price = serializers.DecimalField(source="variant.price", max_digits=10, decimal_places=2, read_only=True)
    line_total = serializers.SerializerMethodField()

    class Meta:
        model = CartItem
        fields = ["id", "variant_id", "product_name", "sku", "unit_price", "quantity", "line_total"]

    def get_line_total(self, obj):
        return obj.line_total()

    def validate_quantity(self, value):
        if value < 1:
            raise serializers.ValidationError("Quantity must be at least 1.")
        return value


class CartSerializer(serializers.ModelSerializer):
    items = CartItemSerializer(many=True, read_only=True)
    subtotal = serializers.SerializerMethodField()
    total = serializers.SerializerMethodField()

    class Meta:
        model = Cart
        fields = ["id", "items", "coupon", "subtotal", "total", "updated_at"]

    def get_subtotal(self, obj):
        return sum((item.line_total() for item in obj.items.all()), start=0)

    def get_total(self, obj):
        # Coupon discount applied server-side; see apps.promotions.services.apply_coupon
        subtotal = self.get_subtotal(obj)
        if obj.coupon_id:
            from apps.promotions.services import calculate_discount
            return subtotal - calculate_discount(obj.coupon, subtotal)
        return subtotal
