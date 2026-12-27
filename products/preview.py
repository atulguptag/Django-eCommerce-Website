"""Unsaved examples for local design previews. Never write to the store database."""
from django.templatetags.static import static
from django.utils.text import slugify

from .models import Brand, Category, Product, ProductImage, ProductVariant


# Each option lists its pack, flavour, sample MRP, sample store price and stock.
EXAMPLES = [
    ("whey", "Whey Protein", "Optimum Nutrition", "Gold Standard 100% Whey", [
        ("2 lb", "Double Rich Chocolate", 4299, 3499, 6),
        ("2 lb", "Vanilla Ice Cream", 4299, 3599, 2),
        ("5 lb", "Double Rich Chocolate", 9999, 7999, 4),
    ]),
    ("creatine", "Creatine", "MuscleBlaze", "Creatine Monohydrate", [
        ("100 g", "Unflavoured", 799, 549, 10),
        ("250 g", "Unflavoured", 1499, 1099, 7),
    ]),
    ("pre", "Pre-Workout", "Cellucor", "C4 Original Pre-Workout", [
        ("30 servings", "Fruit Punch", 2999, 2399, 3),
        ("30 servings", "Icy Blue Razz", 2999, 2499, 0),
    ]),
    ("mass", "Mass Gainers", "Optimum Nutrition", "Serious Mass", [
        ("6 lb", "Chocolate", 5599, 4399, 5),
        ("12 lb", "Chocolate", 9999, 7999, 3),
    ]),
    ("bcaa", "BCAA & EAA", "Scivation", "Xtend Original BCAA", [
        ("30 servings", "Grape", 2999, 2299, 4),
    ]),
    ("vitamins", "Multivitamins", "Optimum Nutrition", "Opti-Men Multivitamin", [
        ("90 tablets", "", 2499, 1999, 8),
    ]),
]


def examples(categories, brands):
    products = []
    for key, name, brand_name, title, options in EXAMPLES:
        slug = next((c.slug for c in categories.values() if c.category_name == name), slugify(name))
        category = categories.setdefault(slug, Category(category_name=name, slug=slug))
        logo = static(f"images/preview/{key}.webp")
        category.category_image = category.category_image or logo
        brand_slug = slugify(brand_name)
        brand = brands.setdefault(brand_slug, Brand(name=brand_name, slug=brand_slug))
        product = Product(product_name=title, slug=f"sample-{key}", category=category,
                          brand=brand, is_featured=True)
        product.sample = True
        product.catalogue_images = [ProductImage(image_url=logo)]
        product.catalogue_variants = [
            ProductVariant(sku=f"sample-{key}-{i}", size_weight=size, flavour=flavour,
                           mrp=mrp, selling_price=price, stock_quantity=stock)
            for i, (size, flavour, mrp, price, stock) in enumerate(options)
        ]
        products.append(product)
    return products
