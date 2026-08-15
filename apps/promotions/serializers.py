from rest_framework import serializers

from .models import Coupon


class CouponSerializer(serializers.ModelSerializer):
    class Meta:
        model = Coupon
        fields = [
            "id", "code", "discount_type", "discount_value", "minimum_order_amount",
            "max_uses_total", "max_uses_per_user", "valid_from", "valid_until", "is_active",
        ]


class ApplyCouponSerializer(serializers.Serializer):
    code = serializers.CharField()
