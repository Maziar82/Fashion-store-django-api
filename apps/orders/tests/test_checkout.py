"""Phase 17/18 — checkout flow, idempotency, and stock validation."""
import pytest

from apps.accounts.models import Address
from apps.cart.models import Cart, CartItem
from apps.catalog.models import Brand, Category, Product, ProductVariant
from apps.inventory.models import Inventory
from apps.orders.models import Order
from apps.orders.services import CheckoutError, checkout

pytestmark = pytest.mark.django_db


@pytest.fixture
def setup_cart(create_user):
    user = create_user()
    category = Category.objects.create(name="Jackets")
    product = Product.objects.create(
        name="Denim Jacket", category=category, base_price=60, status=Product.Status.ACTIVE
    )
    variant = ProductVariant.objects.create(product=product, sku="JKT-BLU-L", size="L", color="Blue")
    Inventory.objects.create(variant=variant, quantity_on_hand=2)
    cart = Cart.objects.create(user=user)
    CartItem.objects.create(cart=cart, variant=variant, quantity=1)
    address = Address.objects.create(
        user=user, full_name="Test User", phone_number="000", country="X",
        city="Y", postal_code="0000", line1="Street 1",
    )
    return user, cart, address, variant


def test_checkout_creates_order_and_reserves_stock(setup_cart):
    user, cart, address, variant = setup_cart
    order = checkout(user=user, cart=cart, shipping_address=address)
    assert order.status == Order.Status.PENDING
    assert order.items.count() == 1
    assert cart.items.count() == 0

    inv = variant.inventory
    inv.refresh_from_db()
    assert inv.quantity_reserved == 1


def test_checkout_empty_cart_raises(setup_cart):
    user, cart, address, _ = setup_cart
    cart.items.all().delete()
    with pytest.raises(CheckoutError):
        checkout(user=user, cart=cart, shipping_address=address)


def test_checkout_is_idempotent(setup_cart):
    user, cart, address, _ = setup_cart
    order1 = checkout(user=user, cart=cart, shipping_address=address, idempotency_key="key-1")
    # Simulate a client retry after a dropped response (Phase 26).
    order2 = checkout(user=user, cart=cart, shipping_address=address, idempotency_key="key-1")
    assert order1.id == order2.id
