"""The public view of the catalogue, shared by browsing and WhatsApp enquiries."""
from django.conf import settings
from django.db.models import Prefetch, Q
from django.urls import reverse

from .models import Brand, Category, Product, ProductImage, ProductVariant
from .preview import examples


def public_option(variant, sample=False):
    # Explicit allowlist. Purchase costs and inventory history stay in admin.
    return {
        "id": variant.sku if sample else str(variant.pk),
        "size": variant.size_weight,
        "flavour": variant.flavour,
        "price": variant.selling_price,
        "mrp": variant.mrp,
        "discount": variant.discount_percentage,
    }


def prepare_product(product):
    product.sample = getattr(product, "sample", False)
    product.url = reverse("get_product", args=[product.slug])
    product.options = [public_option(v, product.sample) for v in product.catalogue_variants]
    # Only show an old base price if the product has no variants.
    if not product.all_options and product.price > 0:
        product.options = [dict(id="legacy", price=product.price, size="", flavour="",
                                mrp=None, discount=0)]
    product.selected = product.options[0] if product.options else None
    product.photos = [i.display_url for i in product.catalogue_images
                      if i.display_url and "via.placeholder.com" not in i.display_url]
    product.photo = next(iter(product.photos), "")
    if not product.category.category_image and product.photo:
        product.category.category_image = product.photo


class Catalogue:
    def __init__(self):
        categories = {c.slug: c for c in Category.objects.filter(is_active=True)}
        brands = {b.slug: b for b in Brand.objects.filter(is_active=True)}
        # Preserve the URL for the original shop record and fix its display spelling.
        for category in categories.values():
            if category.category_name == "Protine":
                category.category_name = "Whey Protein"
        items = Product.objects.filter(is_active=True, category__is_active=True).filter(
            Q(brand__isnull=True) | Q(brand__is_active=True)
        ).select_related("category", "brand").prefetch_related(
            Prefetch("product_variants", to_attr="all_options",
                     queryset=ProductVariant.objects.order_by("selling_price", "size_weight", "flavour")),
            Prefetch("product_images", to_attr="catalogue_images",
                     queryset=ProductImage.objects.order_by("-is_primary", "sort_order", "created_at")),
        ).order_by("-is_featured", "product_name", "pk")
        self.products = list(items)
        for product in self.products:
            product.category = categories[product.category.slug]
            product.catalogue_variants = [v for v in product.all_options if v.is_active]
        if settings.DEBUG and settings.STORE_PREVIEW:
            known = {p.slug for p in self.products}
            samples = []
            for product in examples(categories, brands):
                if product.slug not in known:
                    product.all_options = product.catalogue_variants
                    samples.append(product)
            self.products.extend(samples)
            ordered = [p.category for p in samples]
            self.products.sort(key=lambda p: not p.is_featured)
        else:
            ordered = []
        for product in self.products:
            prepare_product(product)
        self.categories = list(dict.fromkeys(ordered + list(categories.values())))
        self.brands = list(brands.values())
        self.listed = [p for p in self.products if p.options]

    def filter(self, params):
        categories = params.getlist("category")
        brands = params.getlist("brand")
        words = params.get("q", "").casefold().split()
        results = []
        for product in self.listed:
            if categories and product.category.slug not in categories:
                continue
            if brands and (not product.brand or product.brand.slug not in brands):
                continue
            base = f"{product.product_name} {product.category} {product.brand or ''}"
            for i, option in enumerate(product.options):
                sku = product.catalogue_variants[i].sku if product.catalogue_variants else ""
                text = f"{base} {option['size']} {option['flavour']} {sku}".casefold()
                if all(word in text for word in words):
                    product.selected = option
                    results.append(product)
                    break
        order = params.get("sort")
        if order in ("priceAsc", "priceDesc"):
            results.sort(key=lambda p: p.selected["price"], reverse=order == "priceDesc")
        elif order == "name":
            results.sort(key=lambda p: p.product_name.casefold())
        return results
