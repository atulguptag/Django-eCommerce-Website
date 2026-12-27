from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models, transaction
from base.models import BaseModel
from django.utils.text import slugify
from django.utils.html import format_html
from django.contrib.auth.models import User

# Create your models here.


def _unique_slug_for(instance, source):
    max_length = instance._meta.get_field("slug").max_length
    base_slug = slugify(source)[:max_length].rstrip("-") or "item"
    slug = base_slug
    counter = 2
    queryset = instance.__class__.objects.filter(slug=slug)
    if instance.pk:
        queryset = queryset.exclude(pk=instance.pk)

    while queryset.exists():
        suffix = f"-{counter}"
        slug = base_slug[:max_length - len(suffix)] + suffix
        counter += 1
        queryset = instance.__class__.objects.filter(slug=slug)
        if instance.pk:
            queryset = queryset.exclude(pk=instance.pk)
    return slug


class Category(BaseModel):
    category_name = models.CharField(max_length=100)
    slug = models.SlugField(unique=True, null=True, blank=True)
    category_image = models.URLField(max_length=500, blank=True, null=True)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    sort_order = models.PositiveIntegerField(default=0)

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = _unique_slug_for(self, self.category_name)
        super(Category, self).save(*args, **kwargs)

    def __str__(self) -> str:
        return self.category_name

    class Meta:
        verbose_name_plural = "Categories"
        ordering = ["sort_order", "category_name"]


class Brand(BaseModel):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(unique=True, null=True, blank=True)
    description = models.TextField(blank=True)
    logo = models.ImageField(upload_to="brands/", blank=True, null=True)
    logo_url = models.URLField(max_length=500, blank=True, null=True)
    website_url = models.URLField(max_length=500, blank=True, null=True)
    is_active = models.BooleanField(default=True)
    is_featured = models.BooleanField(default=False)
    sort_order = models.PositiveIntegerField(default=0)

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = _unique_slug_for(self, self.name)
        super().save(*args, **kwargs)

    @property
    def display_logo_url(self):
        if self.logo:
            return self.logo.url
        return self.logo_url

    def __str__(self) -> str:
        return self.name

    class Meta:
        ordering = ["sort_order", "name"]


class ColorVariant(BaseModel):
    color_name = models.CharField(max_length=100)
    price = models.IntegerField(default=0)

    def __str__(self) -> str:
        return self.color_name


class SizeVariant(BaseModel):
    size_name = models.CharField(max_length=100)
    price = models.IntegerField(default=0)
    order = models.IntegerField(default=0)

    def __str__(self) -> str:
        return self.size_name


class Product(BaseModel):
    parent = models.ForeignKey(
        'self', related_name='variants', on_delete=models.CASCADE, blank=True, null=True)
    product_name = models.CharField(max_length=100)
    slug = models.SlugField(unique=True, null=True, blank=True)
    category = models.ForeignKey(
        Category, on_delete=models.CASCADE, related_name="products")
    brand = models.ForeignKey(
        Brand, on_delete=models.SET_NULL, related_name="products", null=True, blank=True)
    price = models.IntegerField(default=0)
    product_desription = models.TextField()
    color_variant = models.ManyToManyField(ColorVariant, blank=True)
    size_variant = models.ManyToManyField(SizeVariant, blank=True)
    newest_product = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    is_featured = models.BooleanField(default=False)

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = _unique_slug_for(self, self.product_name)
        super(Product, self).save(*args, **kwargs)

    def __str__(self) -> str:
        return self.product_name

    def get_product_price_by_size(self, size):
        variant = self.product_variants.filter(size_weight=size, is_active=True).order_by("selling_price").first()
        if variant:
            return variant.selling_price
        return self.price + SizeVariant.objects.get(size_name=size).price

    def get_rating(self):
        total = sum(int(review['stars']) for review in self.reviews.values())

        if self.reviews.count() > 0:
            return total / self.reviews.count()
        else:
            return 0

    @property
    def primary_variant(self):
        variants = getattr(self, "catalogue_variants", None)
        if variants is not None:
            return variants[0] if variants else None
        return self.product_variants.filter(is_active=True).order_by("selling_price", "size_weight", "flavour", "pk").first()

    @property
    def display_selling_price(self):
        variant = self.primary_variant
        if variant:
            return variant.selling_price
        return Decimal(self.price or 0)

    @property
    def display_mrp(self):
        variant = self.primary_variant
        return variant.mrp if variant else None

    @property
    def is_in_stock(self):
        variants = getattr(self, "catalogue_variants", None)
        if variants is not None:
            return any(variant.stock_quantity > 0 for variant in variants)
        return self.product_variants.filter(is_active=True, stock_quantity__gt=0).exists()

    @property
    def stock_status(self):
        variants = getattr(self, "catalogue_variants", None)
        if variants is None:
            variants = self.product_variants.filter(is_active=True)
        quantities = [variant.stock_quantity for variant in variants if variant.stock_quantity > 0]
        if not quantities:
            return "out"
        return "low" if max(quantities) <= 3 else "in"

    @property
    def primary_image_url(self):
        images = getattr(self, "catalogue_images", None)
        if images is not None:
            return next((image.display_url for image in images if image.display_url), "")
        image = self.product_images.filter(is_primary=True).order_by("sort_order").first()
        if not image:
            image = self.product_images.order_by("sort_order").first()
        return image.display_url if image else ""

    @property
    def discount_percentage(self):
        variant = self.primary_variant
        if not variant:
            return 0
        return variant.discount_percentage

    class Meta:
        ordering = ["product_name"]


class ProductVariant(BaseModel):
    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name="product_variants")
    sku = models.CharField(max_length=64, unique=True)
    size_weight = models.CharField(max_length=100)
    flavour = models.CharField(max_length=100, blank=True)
    mrp = models.DecimalField(
        max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal("0.00"))])
    selling_price = models.DecimalField(
        max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal("0.00"))])
    purchase_price = models.DecimalField(
        max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal("0.00"))])
    stock_quantity = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    def clean(self):
        if self.selling_price and self.mrp and self.selling_price > self.mrp:
            raise ValidationError({"selling_price": "Selling price cannot be greater than MRP."})

    @property
    def label(self):
        if self.flavour:
            return f"{self.size_weight} - {self.flavour}"
        return self.size_weight

    @property
    def is_in_stock(self):
        return self.is_active and self.stock_quantity > 0

    @property
    def discount_amount(self):
        return max(self.mrp - self.selling_price, Decimal("0.00"))

    @property
    def discount_percentage(self):
        if not self.mrp:
            return 0
        return int((self.discount_amount / self.mrp) * 100)

    def adjust_stock(self, quantity, transaction_type="adjustment", note="", reference="", created_by=None):
        if quantity == 0:
            raise ValidationError("Inventory transaction quantity cannot be zero.")

        with transaction.atomic():
            variant = ProductVariant.objects.select_for_update().get(pk=self.pk)
            new_quantity = variant.stock_quantity + quantity
            if new_quantity < 0:
                raise ValidationError("Inventory transaction cannot make stock negative.")

            variant.stock_quantity = new_quantity
            variant.save(update_fields=["stock_quantity"])
            self.stock_quantity = new_quantity

            return InventoryTransaction.objects.create(
                variant=variant,
                transaction_type=transaction_type,
                quantity=quantity,
                quantity_after=new_quantity,
                note=note,
                reference=reference,
                created_by=created_by,
            )

    def set_stock(self, quantity, note="", reference="", created_by=None):
        if quantity < 0:
            raise ValidationError("Stock quantity cannot be negative.")
        if quantity == self.stock_quantity:
            return None
        return self.adjust_stock(
            quantity - self.stock_quantity,
            transaction_type="adjustment",
            note=note,
            reference=reference,
            created_by=created_by,
        )

    def __str__(self) -> str:
        return f"{self.product.product_name} / {self.label} ({self.sku})"

    class Meta:
        ordering = ["product__product_name", "size_weight", "flavour"]
        constraints = [
            models.UniqueConstraint(
                fields=["product", "size_weight", "flavour"],
                name="unique_product_variant_size_flavour",
            )
        ]


class ProductImage(BaseModel):
    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name='product_images')
    image = models.ImageField(upload_to="products/", blank=True, null=True)
    image_url = models.URLField(
        max_length=500, default='https://via.placeholder.com/500', blank=True, null=True)
    alt_text = models.CharField(max_length=150, blank=True)
    is_primary = models.BooleanField(default=False)
    sort_order = models.PositiveIntegerField(default=0)

    @property
    def display_url(self):
        if self.image:
            return self.image.url
        return self.image_url

    def img_preview(self):
        if not self.display_url:
            return "No Image"
        return format_html('<img src="{}" width="500"/>', self.display_url)

    def __str__(self) -> str:
        return f"Image for {self.product.product_name}"

    class Meta:
        ordering = ["sort_order", "created_at"]


class InventoryTransaction(BaseModel):
    OPENING = "opening"
    PURCHASE = "purchase"
    SALE = "sale"
    ADJUSTMENT = "adjustment"
    RETURN = "return"
    DAMAGE = "damage"

    TRANSACTION_TYPE_CHOICES = [
        (OPENING, "Opening Stock"),
        (PURCHASE, "Purchase / Restock"),
        (SALE, "Sale"),
        (ADJUSTMENT, "Manual Adjustment"),
        (RETURN, "Customer Return"),
        (DAMAGE, "Damage / Loss"),
    ]

    variant = models.ForeignKey(
        ProductVariant, on_delete=models.CASCADE, related_name="inventory_transactions")
    transaction_type = models.CharField(
        max_length=20, choices=TRANSACTION_TYPE_CHOICES, default=ADJUSTMENT)
    quantity = models.IntegerField(help_text="Signed stock change. Use negative values for stock reductions.")
    quantity_after = models.PositiveIntegerField()
    reference = models.CharField(max_length=100, blank=True)
    note = models.TextField(blank=True)
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name="inventory_transactions")

    def clean(self):
        if self.quantity == 0:
            raise ValidationError({"quantity": "Inventory transaction quantity cannot be zero."})

    def __str__(self) -> str:
        return f"{self.variant.sku}: {self.quantity:+d} ({self.quantity_after})"

    class Meta:
        ordering = ["-created_at"]


class Coupon(BaseModel):
    coupon_code = models.CharField(max_length=10)
    is_expired = models.BooleanField(default=False)
    discount_amount = models.IntegerField(default=100)
    minimum_amount = models.IntegerField(default=500)


class ProductReview(BaseModel):
    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name='reviews')
    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name='reviews')
    stars = models.IntegerField(
        default=3, choices=[(i, i) for i in range(1, 6)])
    content = models.TextField(blank=True, null=True)
    date_added = models.DateTimeField(auto_now_add=True)
    likes = models.ManyToManyField(
        User, related_name="liked_reviews", blank=True)
    dislikes = models.ManyToManyField(
        User, related_name="disliked_reviews", blank=True)

    def like_count(self):
        return self.likes.count()

    def dislike_count(self):
        return self.dislikes.count()


class Wishlist(BaseModel):
    user = models.ForeignKey(
        User, on_delete=models.CASCADE, related_name="wishlist")
    product = models.ForeignKey(
        Product, on_delete=models.CASCADE, related_name="wishlisted_by")
    size_variant = models.ForeignKey(SizeVariant, on_delete=models.SET_NULL, null=True,
                                     blank=True, related_name="wishlist_items")

    added_on = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'product', 'size_variant')

    def __str__(self) -> str:
        return f'{self.user.username} - {self.product.product_name} - {self.size_variant.size_name if self.size_variant else "No Size"}'
