"""
Phase 16 — background tasks (Celery). Email/notification sending is moved
here off the request/response cycle. Requires CELERY_BROKER_URL (Redis).
"""
from celery import shared_task

from .models import Notification


@shared_task
def send_order_confirmation_email(user_id, order_number):
    # TODO: integrate real email backend; placeholder keeps flow explicit.
    Notification.objects.create(
        user_id=user_id,
        kind=Notification.Kind.ORDER_UPDATE,
        title=f"Order {order_number} confirmed",
        body="We've received your order and will notify you when it ships.",
    )


@shared_task
def send_verification_email(user_id, token):
    pass  # TODO: render template and send via configured EMAIL_* settings
