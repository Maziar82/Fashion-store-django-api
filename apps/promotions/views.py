from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.cart.models import Cart

from .models import Coupon
from .serializers import ApplyCouponSerializer
from .services import InvalidCouponError, validate_coupon


class ApplyCouponView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = ApplyCouponSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        code = serializer.validated_data["code"]

        cart, _ = Cart.objects.prefetch_related("items__variant__product").get_or_create(user=request.user)
        coupon = Coupon.objects.filter(code=code).first()
        if not coupon:
            return Response({"detail": "Invalid coupon code."}, status=status.HTTP_400_BAD_REQUEST)

        subtotal = sum((item.line_total() for item in cart.items.all()), start=0)
        try:
            validate_coupon(coupon, request.user, subtotal, cart=cart)
        except InvalidCouponError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        cart.coupon = coupon
        cart.save(update_fields=["coupon"])
        from apps.cart.serializers import CartSerializer
        return Response(CartSerializer(cart).data)
