from django.urls import path

from . import views

urlpatterns = [
    path("", views.WishlistListCreateView.as_view(), name="wishlist-list"),
    path("<uuid:pk>/", views.WishlistDeleteView.as_view(), name="wishlist-delete"),
]
