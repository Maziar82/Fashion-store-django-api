from rest_framework import generics, permissions

from apps.accounts.permissions import IsStaffOrAdmin

from .filters import ProductFilter
from .models import Brand, Category, Product
from .serializers import (
    BrandSerializer,
    CategorySerializer,
    ProductDetailSerializer,
    ProductListSerializer,
    ProductVariantWriteSerializer,
    ProductWriteSerializer,
)


class CategoryListView(generics.ListCreateAPIView):
    queryset = Category.objects.filter(is_active=True)
    serializer_class = CategorySerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]

    def get_permissions(self):
        if self.request.method == "POST":
            return [IsStaffOrAdmin()]
        return super().get_permissions()


class BrandListView(generics.ListCreateAPIView):
    queryset = Brand.objects.filter(is_active=True)
    serializer_class = BrandSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]

    def get_permissions(self):
        if self.request.method == "POST":
            return [IsStaffOrAdmin()]
        return super().get_permissions()


class ProductListView(generics.ListCreateAPIView):
    """
    Search & filter (Phase 6): ?search=, ?category=, ?brand=, ?min_price=,
    ?max_price=, ?size=, ?color=, ?min_rating=, ?ordering=base_price,-average_rating
    """

    queryset = (
        Product.objects.filter(status=Product.Status.ACTIVE)
        .select_related("category", "brand")
        .prefetch_related("images", "variants")
        .order_by("-created_at")
    )
    filterset_class = ProductFilter
    search_fields = ["name", "description"]
    ordering_fields = ["base_price", "average_rating", "created_at"]
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]

    def get_serializer_class(self):
        if self.request.method == "POST":
            return ProductWriteSerializer
        return ProductListSerializer

    def get_permissions(self):
        if self.request.method == "POST":
            return [IsStaffOrAdmin()]
        return super().get_permissions()


class ProductDetailView(generics.RetrieveUpdateDestroyAPIView):
    queryset = Product.objects.select_related("category", "brand").prefetch_related(
        "images", "variants", "variants__inventory"
    )
    serializer_class = ProductDetailSerializer
    lookup_field = "slug"
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]

    def get_permissions(self):
        if self.request.method in ("PUT", "PATCH", "DELETE"):
            return [IsStaffOrAdmin()]
        return super().get_permissions()


class ProductVariantCreateView(generics.CreateAPIView):
    """
    Admin-panel endpoint: create a variant (size/color/SKU) for an existing
    product, with an optional starting stock count. Full variant editing
    and image uploads remain in the Django admin for now.
    """

    serializer_class = ProductVariantWriteSerializer
    permission_classes = [IsStaffOrAdmin]
