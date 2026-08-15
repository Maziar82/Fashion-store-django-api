from django.shortcuts import get_object_or_404
from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.orders.models import Order

from .serializers import (
    InitiatePaymentSerializer,
    PaymentCallbackSerializer,
    PaymentSerializer,
)
from .services import PaymentError, initiate_payment, process_callback


class InitiatePaymentView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = InitiatePaymentSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        order = get_object_or_404(
            Order, order_number=serializer.validated_data["order_number"], user=request.user
        )
        try:
            payment = initiate_payment(order)
        except PaymentError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(PaymentSerializer(payment).data, status=status.HTTP_201_CREATED)


class PaymentCallbackView(APIView):
    """Simulates the payment provider's webhook. In production this endpoint
    verifies a signature header instead of trusting AllowAny."""

    permission_classes = [permissions.AllowAny]

    def post(self, request):
        serializer = PaymentCallbackSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        try:
            payment = process_callback(
                provider_reference=serializer.validated_data["provider_reference"],
                result=serializer.validated_data["result"],
                idempotency_key=serializer.validated_data["idempotency_key"],
                raw_payload=request.data,
            )
        except PaymentError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        if payment is None:
            return Response({"detail": "Duplicate callback ignored."}, status=status.HTTP_200_OK)
        return Response(PaymentSerializer(payment).data)
