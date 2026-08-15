from django.urls import path

from . import views

urlpatterns = [
    path("apply-coupon/", views.ApplyCouponView.as_view(), name="apply-coupon"),
]
