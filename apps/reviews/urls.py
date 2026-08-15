from django.urls import path

from . import views

urlpatterns = [
    path("", views.ReviewCreateView.as_view(), name="review-create"),
    path("product/<uuid:product_id>/", views.ProductReviewListView.as_view(), name="product-reviews"),
]
