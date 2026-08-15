"""
Seeds the database with sample categories, brands, products, variants,
and stock so the API / admin panel / Swagger docs have real data to explore.

Usage:
    python manage.py seed_data
    python manage.py seed_data --flush   # wipe seeded data first
"""
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction

from apps.catalog.models import Brand, Category, Product, ProductVariant
from apps.inventory.models import Inventory
from apps.promotions.models import Coupon
from django.utils import timezone
from datetime import timedelta


CATALOG = [
    {
        "category": "T-Shirts",
        "brand": "Northline",
        "products": [
            {
                "name": "Classic Cotton T-Shirt",
                "description": "A soft, breathable everyday cotton t-shirt.",
                "base_price": Decimal("19.99"),
                "variants": [
                    ("S", "Black", 25), ("M", "Black", 30), ("L", "Black", 20),
                    ("S", "White", 15), ("M", "White", 18), ("L", "White", 0),
                ],
            },
            {
                "name": "Graphic Print Tee",
                "description": "Relaxed fit tee with an original graphic print.",
                "base_price": Decimal("24.99"),
                "variants": [
                    ("M", "Grey", 12), ("L", "Grey", 10), ("XL", "Grey", 5),
                ],
            },
        ],
    },
    {
        "category": "Jackets",
        "brand": "Northline",
        "products": [
            {
                "name": "Denim Jacket",
                "description": "Classic mid-weight denim jacket with button front.",
                "base_price": Decimal("64.99"),
                "variants": [
                    ("M", "Blue", 8), ("L", "Blue", 6), ("XL", "Blue", 2),
                ],
            },
        ],
    },
    {
        "category": "Sneakers",
        "brand": "Stridewell",
        "products": [
            {
                "name": "Court Classic Sneaker",
                "description": "Low-top leather sneaker with rubber sole.",
                "base_price": Decimal("89.99"),
                "variants": [
                    ("40", "White", 7), ("41", "White", 9), ("42", "White", 4),
                    ("42", "Black", 6), ("43", "Black", 0),
                ],
            },
        ],
    },
]


class Command(BaseCommand):
    help = "Seed the database with sample catalog data and a demo coupon."

    def add_arguments(self, parser):
        parser.add_argument(
            "--flush", action="store_true",
            help="Delete existing seeded categories/brands/products before reseeding.",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        if options["flush"]:
            self.stdout.write("Flushing existing catalog data...")
            Product.objects.all().delete()
            Category.objects.all().delete()
            Brand.objects.all().delete()
            Coupon.objects.filter(code="WELCOME10").delete()

        created_products = 0
        created_variants = 0

        for block in CATALOG:
            category, _ = Category.objects.get_or_create(name=block["category"])
            brand, _ = Brand.objects.get_or_create(name=block["brand"])

            for p in block["products"]:
                product, created = Product.objects.get_or_create(
                    name=p["name"],
                    category=category,
                    defaults={
                        "brand": brand,
                        "description": p["description"],
                        "base_price": p["base_price"],
                        "status": Product.Status.ACTIVE,
                    },
                )
                if created:
                    created_products += 1

                for size, color, stock in p["variants"]:
                    sku = f"{product.name[:3].upper()}-{size}-{color[:3].upper()}"
                    variant, v_created = ProductVariant.objects.get_or_create(
                        product=product, size=size, color=color,
                        defaults={"sku": sku},
                    )
                    if v_created:
                        created_variants += 1
                    Inventory.objects.update_or_create(
                        variant=variant, defaults={"quantity_on_hand": stock}
                    )

        coupon, coupon_created = Coupon.objects.get_or_create(
            code="WELCOME10",
            defaults={
                "discount_type": Coupon.DiscountType.PERCENTAGE,
                "discount_value": Decimal("10"),
                "minimum_order_amount": Decimal("0"),
                "max_uses_per_user": 1,
                "valid_from": timezone.now(),
                "valid_until": timezone.now() + timedelta(days=365),
                "is_active": True,
            },
        )

        self.stdout.write(self.style.SUCCESS(
            f"Seed complete: {created_products} products, {created_variants} variants "
            f"created. Coupon 'WELCOME10' {'created' if coupon_created else 'already existed'}."
        ))
