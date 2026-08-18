from rest_framework import permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Cart, CartItem
from .serializers import CartSerializer


def _serialize_cart(cart):
    """
    Phase 20 — re-fetch the cart with items/variant/product prefetched right
    before serialization, so CartSerializer (which touches item.variant.price,
    item.variant.product.name, etc. for every item) issues a constant number
    of queries instead of 2 extra queries per line item (N+1).
    """
    cart = Cart.objects.select_related("coupon").prefetch_related(
        "items__variant__product"
    ).get(pk=cart.pk)
    return CartSerializer(cart).data


class CartDetailView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get_cart(self, request):
        cart, _ = Cart.objects.get_or_create(user=request.user)
        return cart

    def get(self, request):
        cart = self.get_cart(request)
        return Response(_serialize_cart(cart))


class CartItemAddView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        cart, _ = Cart.objects.get_or_create(user=request.user)
        variant_id = request.data.get("variant_id")
        quantity = int(request.data.get("quantity", 1))
        if quantity < 1:
            return Response({"detail": "Quantity must be at least 1."}, status=status.HTTP_400_BAD_REQUEST)

        item, created = CartItem.objects.get_or_create(
            cart=cart, variant_id=variant_id, defaults={"quantity": quantity}
        )
        if not created:
            item.quantity += quantity
            item.save(update_fields=["quantity"])
        return Response(_serialize_cart(cart), status=status.HTTP_201_CREATED)


class CartItemUpdateView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def patch(self, request, pk):
        item = CartItem.objects.filter(pk=pk, cart__user=request.user).first()
        if not item:
            return Response(status=status.HTTP_404_NOT_FOUND)
        quantity = int(request.data.get("quantity", item.quantity))
        if quantity < 1:
            return Response({"detail": "Quantity must be at least 1."}, status=status.HTTP_400_BAD_REQUEST)
        item.quantity = quantity
        item.save(update_fields=["quantity"])
        return Response(_serialize_cart(item.cart))

    def delete(self, request, pk):
        item = CartItem.objects.filter(pk=pk, cart__user=request.user).first()
        if not item:
            return Response(status=status.HTTP_404_NOT_FOUND)
        cart = item.cart
        item.delete()
        return Response(_serialize_cart(cart))


class CartClearView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        cart, _ = Cart.objects.get_or_create(user=request.user)
        cart.items.all().delete()
        cart.coupon = None
        cart.save(update_fields=["coupon"])
        return Response(_serialize_cart(cart))
