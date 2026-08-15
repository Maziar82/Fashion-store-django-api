from django.urls import path

from . import views

urlpatterns = [
    path("", views.CartDetailView.as_view(), name="cart-detail"),
    path("items/", views.CartItemAddView.as_view(), name="cart-item-add"),
    path("items/<uuid:pk>/", views.CartItemUpdateView.as_view(), name="cart-item-update"),
    path("clear/", views.CartClearView.as_view(), name="cart-clear"),
]
