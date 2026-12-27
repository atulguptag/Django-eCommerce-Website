from django.contrib.admin import AdminSite
from django.core.paginator import Paginator
from django.db.models import Exists, OuterRef, Prefetch, Q
from django.template.response import TemplateResponse

from .models import Category, Product, ProductImage, ProductVariant


class StoreAdminSite(AdminSite):
    index_template = "admin/store_dashboard.html"
    site_header = "Sardar Ji Catalogue Admin"
    site_title = "Sardar Ji Admin"
    index_title = "Catalogue management"

    def index(self, request, extra_context=None):
        products = self.get_model_admin(Product)
        if not products.has_view_permission(request):
            return super().index(request, extra_context)

        params = request.GET
        search = params.get("q", "").strip()
        category = params.get("category", "")
        visibility = params.get("visibility", "")
        variants = ProductVariant.objects.filter(product=OuterRef("pk"))
        # Match the public catalogue, including older, single-price products.
        items = Product.objects.annotate(
            listed=(
                Q(is_active=True, category__is_active=True)
                & (Q(brand__isnull=True) | Q(brand__is_active=True))
                & (Exists(variants.filter(is_active=True)) | (~Exists(variants) & Q(price__gt=0)))
            )
        )
        total = items.count()
        published = items.filter(listed=True).count()
        if search:
            items, duplicates = products.get_search_results(request, items, search)
            if duplicates:
                items = items.distinct()
        if category:
            items = items.filter(category__slug=category)
        if visibility in ("published", "hidden"):
            items = items.filter(listed=visibility == "published")
        if visibility == "featured":
            items = items.filter(is_featured=True)
        items = items.select_related("brand", "category").prefetch_related(
            Prefetch("product_variants", to_attr="catalogue_variants",
                     queryset=ProductVariant.objects.filter(is_active=True).order_by("selling_price")),
            Prefetch("product_images", to_attr="catalogue_images",
                     queryset=ProductImage.objects.order_by("-is_primary", "sort_order", "created_at")),
        ).order_by("-updated_at", "product_name", "pk")
        page = Paginator(items, 20).get_page(params.get("page"))
        context = {
            "catalogue": page,
            "total": total,
            "published": published,
            "hidden": total - published,
            "can_edit": products.has_change_permission(request),
            "search": search,
            "category_slug": category,
            "visibility": visibility,
            "categories": Category.objects.all(),
            **(extra_context or {}),
        }
        if request.headers.get("HX-Request") == "true":
            return TemplateResponse(request, "admin/store_rows.html", context)
        return super().index(request, context)
