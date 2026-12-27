from decimal import Decimal
from pathlib import Path

from django import forms
from django.contrib import admin
from django.contrib.auth.models import Group
from django.core.exceptions import ValidationError
from django.db import models, transaction
from django.utils.html import format_html
from django.shortcuts import redirect

from .models import (
    Brand,
    Category,
    InventoryTransaction,
    Product,
    ProductImage,
    ProductVariant,
)


try:
    admin.site.unregister(Group)
except admin.sites.NotRegistered:
    pass


class CataloguePhotoField(forms.ImageField):
    """Apply the same upload limits in the editor and standalone admin forms."""

    def to_python(self, data):
        if data and data.size > 8 * 1024 * 1024:
            raise ValidationError("Use an image under 8 MB.")
        upload = super().to_python(data)
        if upload:
            formats = {".jpg": "JPEG", ".jpeg": "JPEG", ".png": "PNG", ".webp": "WEBP"}
            if formats.get(Path(upload.name).suffix.lower()) != upload.image.format:
                raise ValidationError("Upload a JPEG, PNG or WebP with its correct file extension.")
            if upload.image.width * upload.image.height > 25000000:
                raise ValidationError("Use a photo of 25 megapixels or less.")
        return upload


class CataloguePhotos:
    formfield_overrides = {models.ImageField: {"form_class": CataloguePhotoField}}


class CategoryAdminForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = "__all__"
        widgets = {
            "category_image": forms.URLInput(
                attrs={
                    "placeholder": "Optional image URL. Product media can move to R2 later.",
                    "style": "width: 100%;",
                }
            )
        }


class ProductAdminForm(forms.ModelForm):
    product_desription = forms.CharField(
        label="Description", required=False, widget=forms.Textarea(attrs={"rows": 3}),
    )

    class Meta:
        model = Product
        fields = "__all__"
        labels = {"product_desription": "Description"}
        help_texts = {
            "is_active": "Visible to customers when selected.",
            "is_featured": "Show in the featured products section on the homepage.",
        }


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    form = CategoryAdminForm
    list_display = ["category_name", "is_active", "sort_order", "image_preview"]
    list_editable = ["is_active", "sort_order"]
    list_filter = ["is_active"]
    search_fields = ["category_name"]
    prepopulated_fields = {"slug": ("category_name",)}
    ordering = ["sort_order", "category_name"]

    def image_preview(self, obj):
        if obj.category_image:
            return format_html(
                '<img src="{}" width="50" height="50" style="object-fit: cover;" />',
                obj.category_image,
            )
        return "No Image"

    image_preview.short_description = "Preview"


@admin.register(Brand)
class BrandAdmin(CataloguePhotos, admin.ModelAdmin):
    list_display = ["name", "is_active", "is_featured", "sort_order", "logo_preview"]
    list_editable = ["is_active", "is_featured", "sort_order"]
    list_filter = ["is_active", "is_featured"]
    search_fields = ["name", "description"]
    prepopulated_fields = {"slug": ("name",)}
    ordering = ["sort_order", "name"]

    def logo_preview(self, obj):
        if obj.display_logo_url:
            return format_html(
                '<img src="{}" width="50" height="50" style="object-fit: contain;" />',
                obj.display_logo_url,
            )
        return "No Logo"

    logo_preview.short_description = "Logo"


class ProductPhotoForm(forms.ModelForm):
    class Meta:
        model = ProductImage
        fields = "__all__"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance._state.adding:
            self.initial["image_url"] = ""

    def clean(self):
        data = super().clean()
        if not data.get("image") and not data.get("image_url"):
            raise ValidationError("Upload a photo or enter an image URL.")
        return data


class ProductImageInline(CataloguePhotos, admin.StackedInline):
    form = ProductPhotoForm
    model = ProductImage
    extra = 0
    show_change_link = True
    fields = ["image", "image_url", "alt_text", "is_primary", "sort_order", "image_preview"]
    readonly_fields = ["image_preview"]

    def get_extra(self, request, obj=None, **kwargs):
        return int(obj is None or not obj.product_images.exists())

    def image_preview(self, obj):
        if obj.display_url and "via.placeholder.com" not in obj.display_url:
            return format_html(
                '<img src="{}" width="180" style="object-fit: contain;" />',
                obj.display_url,
            )
        return "No Image"

    image_preview.short_description = "Preview"


class PriceForm(forms.ModelForm):
    selling_price = forms.DecimalField(
        label="Selling price (₹)", min_value=Decimal("0.01"), max_digits=10, decimal_places=2,
    )
    mrp = forms.DecimalField(
        label="MRP (₹)", required=False, min_value=Decimal("0.01"), max_digits=10,
        decimal_places=2, widget=forms.NumberInput(attrs={"placeholder": "Same as selling price"}),
    )
    size_weight = forms.CharField(
        label="Pack size", required=False, max_length=100,
        widget=forms.TextInput(attrs={"placeholder": "e.g. 1 kg"}),
    )

    class Meta:
        model = ProductVariant
        fields = ["selling_price", "mrp", "size_weight", "flavour", "is_active"]
        labels = {"is_active": "Show this option"}

    def clean_size_weight(self):
        return self.cleaned_data["size_weight"] or "Standard"

    def clean(self):
        data = super().clean()
        if not data.get("mrp") and "selling_price" in data:
            data["mrp"] = data["selling_price"]
        if self.instance._state.adding:
            self.instance.sku = f"SJ-{self.instance.pk.hex.upper()}"
            self.instance.purchase_price = 0
        return data


class ProductVariantInline(admin.StackedInline):
    model = ProductVariant
    form = PriceForm
    min_num = 1
    extra = 0
    fields = PriceForm.Meta.fields

    def get_formset(self, request, obj=None, **kwargs):
        return super().get_formset(request, obj, validate_min=True, **kwargs)


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    form = ProductAdminForm
    change_form_template = "admin/store_product.html"
    list_display = [
        "image_thumbnail",
        "product_name",
        "brand",
        "category",
        "display_selling_price",
        "variant_count",
        "is_active",
        "is_featured",
    ]
    list_editable = ["is_active", "is_featured"]
    list_filter = ["is_active", "is_featured", "brand", "category"]
    search_fields = ["product_name", "brand__name", "category__category_name", "product_variants__sku"]
    inlines = [ProductVariantInline, ProductImageInline]
    list_per_page = 25
    actions = ["mark_active", "mark_inactive", "mark_featured", "remove_featured"]
    fieldsets = [
        (
            "Product details",
            {
                "fields": [
                    "product_name",
                    "brand",
                    "category",
                    "product_desription",
                ]
            },
        ),
        ("Storefront visibility", {"fields": ["is_active", "is_featured"]}),
    ]

    def get_formset_kwargs(self, request, obj, inline, prefix):
        kwargs = super().get_formset_kwargs(request, obj, inline, prefix)
        if (request.method == "GET" and isinstance(inline, ProductVariantInline)
                and obj.price and not obj.product_variants.exists()):
            kwargs["initial"] = [{"selling_price": obj.price}]
        return kwargs

    def response_post_save_add(self, request, obj):
        return redirect("admin:index")

    def response_post_save_change(self, request, obj):
        return redirect("admin:index")

    def get_queryset(self, request):
        return super().get_queryset(request).select_related("brand", "category").prefetch_related(
            "product_variants", "product_images"
        )

    @admin.display(description="Image")
    def image_thumbnail(self, obj):
        if obj.primary_image_url:
            return format_html(
                '<img src="{}" width="44" height="44" style="object-fit: contain;" />',
                obj.primary_image_url,
            )
        return "-"

    def variant_count(self, obj):
        return obj.product_variants.count()

    variant_count.short_description = "Variants"

    @admin.action(description="Show selected products on storefront")
    def mark_active(self, request, queryset):
        queryset.update(is_active=True)

    @admin.action(description="Hide selected products from storefront")
    def mark_inactive(self, request, queryset):
        queryset.update(is_active=False)

    @admin.action(description="Add selected products to homepage")
    def mark_featured(self, request, queryset):
        queryset.update(is_featured=True)

    @admin.action(description="Remove selected products from homepage")
    def remove_featured(self, request, queryset):
        queryset.update(is_featured=False)


@admin.register(ProductVariant)
class ProductVariantAdmin(admin.ModelAdmin):
    list_display = [
        "sku",
        "product",
        "size_weight",
        "flavour",
        "mrp",
        "selling_price",
        "purchase_price",
        "stock_quantity",
        "is_active",
    ]
    list_filter = ["is_active", "product__brand", "product__category"]
    search_fields = ["sku", "product__product_name", "size_weight", "flavour"]
    readonly_fields = ["discount_display"]
    autocomplete_fields = ["product"]
    list_select_related = ["product", "product__brand", "product__category"]
    list_per_page = 30

    def discount_display(self, obj):
        return f"{obj.discount_percentage}%"

    discount_display.short_description = "Discount"


@admin.register(ProductImage)
class ProductImageAdmin(CataloguePhotos, admin.ModelAdmin):
    list_display = ["product", "is_primary", "sort_order", "image_thumbnail"]
    list_filter = ["is_primary"]
    search_fields = ["product__product_name", "alt_text"]
    readonly_fields = ["img_preview"]
    autocomplete_fields = ["product"]
    list_select_related = ["product"]
    list_per_page = 30

    def image_thumbnail(self, obj):
        if obj.display_url:
            return format_html(
                '<img src="{}" width="50" height="50" style="object-fit: cover;" />',
                obj.display_url,
            )
        return "No Image"

    image_thumbnail.short_description = "Thumbnail"


@admin.register(InventoryTransaction)
class InventoryTransactionAdmin(admin.ModelAdmin):
    list_display = [
        "variant",
        "transaction_type",
        "quantity",
        "quantity_after",
        "reference",
        "created_by",
        "created_at",
    ]
    list_filter = ["transaction_type", "variant__product__brand", "variant__product__category"]
    search_fields = ["variant__sku", "variant__product__product_name", "reference", "note"]
    autocomplete_fields = ["variant"]
    readonly_fields = ["quantity_after", "created_by"]
    list_select_related = ["variant", "variant__product", "created_by"]
    list_per_page = 30

    def get_changeform_initial(self, request):
        initial = super().get_changeform_initial(request)
        if request.GET.get("variant"):
            initial["variant"] = request.GET["variant"]
        return initial

    def get_readonly_fields(self, request, obj=None):
        if obj:
            return [field.name for field in self.model._meta.fields]
        return self.readonly_fields

    def has_delete_permission(self, request, obj=None):
        return False

    def save_model(self, request, obj, form, change):
        if change:
            return

        if obj.quantity == 0:
            raise ValidationError("Inventory transaction quantity cannot be zero.")

        with transaction.atomic():
            variant = ProductVariant.objects.select_for_update().get(pk=obj.variant.pk)
            new_quantity = variant.stock_quantity + obj.quantity
            if new_quantity < 0:
                raise ValidationError("Inventory transaction cannot make stock negative.")

            variant.stock_quantity = new_quantity
            variant.save(update_fields=["stock_quantity"])
            obj.quantity_after = new_quantity
            obj.created_by = request.user
            super().save_model(request, obj, form, change)
