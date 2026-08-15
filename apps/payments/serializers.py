from rest_framework import serializers

from .models import Payment


class PaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Payment
        fields = ["id", "provider", "provider_reference", "amount", "status", "created_at"]
        read_only_fields = fields


class InitiatePaymentSerializer(serializers.Serializer):
    order_number = serializers.CharField()


class PaymentCallbackSerializer(serializers.Serializer):
    provider_reference = serializers.CharField()
    result = serializers.ChoiceField(choices=["success", "failure", "timeout"])
    idempotency_key = serializers.CharField()
