"""Phase 17/26 — duplicate payment callback protection."""
import pytest

from apps.accounts.models import Address
from apps.cart.models import Cart, CartItem
from apps.catalog.models import Category, Product, ProductVariant
from apps.inventory.models import Inventory
from apps.orders.models import Order
from apps.orders.services import checkout
from apps.payments.services import initiate_payment, process_callback

pytestmark = pytest.mark.django_db


@pytest.fixture
def paid_order_setup(create_user):
    user = create_user()
    category = Category.objects.create(name="Shoes")
    product = Product.objects.create(name="Sneaker", category=category, base_price=80, status=Product.Status.ACTIVE)
    variant = ProductVariant.objects.create(product=product, sku="SNK-42", size="42", color="White")
    Inventory.objects.create(variant=variant, quantity_on_hand=3)
    cart = Cart.objects.create(user=user)
    CartItem.objects.create(cart=cart, variant=variant, quantity=1)
    address = Address.objects.create(
        user=user, full_name="T", phone_number="0", country="X", city="Y", postal_code="0", line1="S",
    )
    order = checkout(user=user, cart=cart, shipping_address=address)
    payment = initiate_payment(order)
    return order, payment, variant


def test_successful_callback_marks_order_paid(paid_order_setup):
    order, payment, variant = paid_order_setup
    process_callback(
        provider_reference=payment.provider_reference, result="success",
        idempotency_key="cb-1", raw_payload={},
    )
    order.refresh_from_db()
    assert order.status == Order.Status.PAID


def test_duplicate_callback_does_not_double_process(paid_order_setup):
    order, payment, variant = paid_order_setup
    process_callback(
        provider_reference=payment.provider_reference, result="success",
        idempotency_key="cb-2", raw_payload={},
    )
    inv_before = variant.inventory
    inv_before.refresh_from_db()
    on_hand_after_first = inv_before.quantity_on_hand

    # Same idempotency key retried — must be a no-op, not a second sale.
    process_callback(
        provider_reference=payment.provider_reference, result="success",
        idempotency_key="cb-2", raw_payload={},
    )
    inv_after = variant.inventory
    inv_after.refresh_from_db()
    assert inv_after.quantity_on_hand == on_hand_after_first


def test_failed_payment_releases_reserved_stock(paid_order_setup):
    order, payment, variant = paid_order_setup
    process_callback(
        provider_reference=payment.provider_reference, result="failure",
        idempotency_key="cb-3", raw_payload={},
    )
    order.refresh_from_db()
    assert order.status == Order.Status.PAYMENT_FAILED
    inv = variant.inventory
    inv.refresh_from_db()
    assert inv.quantity_reserved == 0
