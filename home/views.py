from django.conf import settings
from django.core.paginator import Paginator
from django.http import Http404
from django.shortcuts import render
from django.templatetags.static import static
from django.views.decorators.http import require_GET
from django.views.decorators.vary import vary_on_headers

from products.catalogue import Catalogue


@require_GET
def index(request):
    store = Catalogue()
    return render(request, "home/index.html", {
        "categories": store.categories[:8],
        "brands": store.brands[:8],
        "featured_products": store.listed[:8],
    })


@require_GET
@vary_on_headers("HX-Request", "HX-History-Restore-Request")
def catalogue(request):
    store = Catalogue()
    params = request.GET
    products = Paginator(store.filter(params), 16).get_page(params.get("page"))
    partial = request.headers.get("HX-Request") and not request.headers.get("HX-History-Restore-Request")
    template = "components/results.html" if partial else "home/catalogue.html"
    return render(request, template, {
        "products": products,
        "categories": store.categories,
        "brands": store.brands,
        "selected_categories": params.getlist("category"),
        "selected_brands": params.getlist("brand"),
        "selected_sort": params.get("sort"),
        "query": params.get("q", ""),
    })


def information(request):
    return render(request, "home/information.html", {"page": request.resolver_match.url_name})


@require_GET
def style_guide(request):
    if not settings.DEBUG:
        raise Http404

    demo_brand = {'name': 'Demo Nutrition', 'slug': 'demo-nutrition'}
    demo_product = {
        'product_name': 'Whey Protein Blend',
        'slug': 'demo-whey-protein',
        'brand': demo_brand,
        'primary_image_url': static('images/demo-supplement.jpg'),
        'primary_variant': {'size_weight': '1.8 kg', 'flavour': 'Chocolate'},
        'display_selling_price': 5499,
        'display_mrp': 6499,
        'discount_percentage': 15,
    }
    demo_product_no_image = {
        **demo_product,
        'product_name': 'Creatine Monohydrate',
        'slug': 'demo-creatine',
        'primary_image_url': '',
        'primary_variant': {'size_weight': '300 g', 'flavour': ''},
        'display_selling_price': 1299,
        'display_mrp': 1499,
        'discount_percentage': 13,
    }
    return render(request, 'home/style_guide.html', {
        'demo_product': demo_product,
        'demo_product_no_image': demo_product_no_image,
        'demo_category': {'category_name': 'Whey Protein', 'slug': 'whey-protein'},
        'demo_brand': demo_brand,
    })
