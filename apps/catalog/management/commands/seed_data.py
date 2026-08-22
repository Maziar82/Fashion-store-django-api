"""
Seeds the database with sample categories, brands, products, variants,
stock, generated placeholder product images, and a demo coupon — so the
API / admin panel / Swagger docs / storefront all have real, visible data
to explore instead of empty lists and "No image" placeholders.

Usage:
    python manage.py seed_data
    python manage.py seed_data --flush   # wipe seeded data first
"""
import io
from datetime import timedelta
from decimal import Decimal

from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from apps.catalog.models import Brand, Category, Product, ProductImage, ProductVariant
from apps.inventory.models import Inventory
from apps.promotions.models import Coupon

CATALOG = [
    {
        "category": "T-Shirts",
        "brand": "Northline",
        "color_hex": "#47592F",  # moss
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
            {
                "name": "Striped Boat-Neck Tee",
                "description": "Nautical-striped tee in midweight cotton jersey.",
                "base_price": Decimal("22.50"),
                "variants": [
                    ("S", "Navy/White", 10), ("M", "Navy/White", 14),
                ],
            },
        ],
    },
    {
        "category": "Jackets",
        "brand": "Northline",
        "color_hex": "#8A6A3E",  # brass-dark
        "products": [
            {
                "name": "Denim Jacket",
                "description": "Classic mid-weight denim jacket with button front.",
                "base_price": Decimal("64.99"),
                "variants": [
                    ("M", "Blue", 8), ("L", "Blue", 6), ("XL", "Blue", 2),
                ],
            },
            {
                "name": "Wool Overcoat",
                "description": "Tailored wool-blend overcoat for cold weather.",
                "base_price": Decimal("189.00"),
                "variants": [
                    ("M", "Charcoal", 5), ("L", "Charcoal", 4),
                ],
            },
        ],
    },
    {
        "category": "Sneakers",
        "brand": "Stridewell",
        "color_hex": "#A6483A",  # clay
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
            {
                "name": "Trail Runner",
                "description": "Lightweight trail sneaker with grip outsole.",
                "base_price": Decimal("104.00"),
                "variants": [
                    ("41", "Olive", 8), ("42", "Olive", 6),
                ],
            },
        ],
    },
    {
        "category": "Knitwear",
        "brand": "Stridewell",
        "color_hex": "#2B3A1C",  # moss-dark
        "products": [
            {
                "name": "Cable Knit Sweater",
                "description": "Chunky cable-knit sweater in merino wool blend.",
                "base_price": Decimal("74.00"),
                "variants": [
                    ("S", "Cream", 9), ("M", "Cream", 11), ("L", "Cream", 6),
                ],
            },
        ],
    },
    {
        "category": "Dresses",
        "brand": None,
        "color_hex": "#B08D57",  # brass
        "products": [
            {
                "name": "Wrap Midi Dress",
                "description": "Flowing wrap dress in a lightweight viscose blend.",
                "base_price": Decimal("58.00"),
                "variants": [
                    ("S", "Terracotta", 7), ("M", "Terracotta", 9), ("L", "Terracotta", 3),
                ],
            },
        ],
    },
    {
        "category": "Accessories",
        "brand": None,
        "color_hex": "#5C7040",
        "products": [
            {
                "name": "Leather Belt",
                "description": "Full-grain leather belt with brass buckle.",
                "base_price": Decimal("34.00"),
                "variants": [
                    ("M", "Brown", 20), ("L", "Brown", 14),
                ],
            },
        ],
    },
]


def _generate_placeholder_image(product_name: str, hex_color: str) -> ContentFile:
    """
    Renders a simple branded placeholder (solid color + product name) so
    seeded products have a real image instead of showing "No image" —
    Pillow is already a backend dependency (Phase 19 upload validation).
    """
    from PIL import Image, ImageDraw, ImageFont

    width, height = 900, 1200
    img = Image.new("RGB", (width, height), color=hex_color)
    draw = ImageDraw.Draw(img)

    try:
        font = ImageFont.truetype("DejaVuSans-Bold.ttf", 48)
    except Exception:
        font = ImageFont.load_default()

    # Wrap the product name across a few lines, centered.
    words = product_name.split()
    lines, current = [], ""
    for word in words:
        trial = f"{current} {word}".strip()
        if len(trial) > 16:
            lines.append(current)
            current = word
        else:
            current = trial
    if current:
        lines.append(current)

    total_height = len(lines) * 60
    y = (height - total_height) // 2
    for line in lines:
        bbox = draw.textbbox((0, 0), line, font=font)
        text_width = bbox[2] - bbox[0]
        draw.text(((width - text_width) / 2, y), line, fill="#F6F3EC", font=font)
        y += 60

    buffer = io.BytesIO()
    img.save(buffer, format="JPEG", quality=85)
    return ContentFile(buffer.getvalue(), name=f"{product_name.lower().replace(' ', '-')}.jpg")


class Command(BaseCommand):
    help = "Seed the database with sample catalog data, placeholder images, and a demo coupon."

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
        created_images = 0

        for block in CATALOG:
            category, _ = Category.objects.get_or_create(name=block["category"])
            brand = None
            if block["brand"]:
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

                if not product.images.exists():
                    image_file = _generate_placeholder_image(product.name, block["color_hex"])
                    image = ProductImage(product=product, is_primary=True, alt_text=product.name)
                    image.image.save(image_file.name, image_file, save=True)
                    created_images += 1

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
            f"Seed complete: {created_products} products, {created_variants} variants, "
            f"{created_images} images created. Coupon 'WELCOME10' "
            f"{'created' if coupon_created else 'already existed'}."
        ))
