"""Phase 14 — only eligible purchasers (delivered order) may review; no duplicates."""
from django.core.exceptions import ValidationError
from django.db import transaction
from django.db.models import Avg, Count

from apps.orders.models import Order, OrderItem

from .models import Review


class ReviewError(ValidationError):
    pass


def get_eligible_order_item(user, product):
    return (
        OrderItem.objects.filter(
            variant__product=product,
            order__user=user,
            order__status=Order.Status.DELIVERED,
        )
        .exclude(review__isnull=False)
        .first()
    )


@transaction.atomic
def create_review(*, user, product, rating: int, comment: str = ""):
    if Review.objects.filter(user=user, product=product).exists():
        raise ReviewError("You have already reviewed this product.")

    order_item = get_eligible_order_item(user, product)
    if order_item is None:
        raise ReviewError("Only customers with a delivered order for this product may review it.")

    review = Review.objects.create(
        product=product, user=user, order_item=order_item, rating=rating, comment=comment
    )
    recalculate_product_rating(product)
    return review


def recalculate_product_rating(product):
    stats = product.reviews.aggregate(avg=Avg("rating"), count=Count("id"))
    product.average_rating = round(stats["avg"] or 0, 2)
    product.review_count = stats["count"]
    product.save(update_fields=["average_rating", "review_count"])
