from decimal import Decimal

from django.db import connection
from django.test import TestCase, override_settings
from django.test.utils import CaptureQueriesContext

from products.models import Brand, Category, Product, ProductImage, ProductVariant


class CatalogueOnlyRouteTests(TestCase):
    def test_customer_account_and_review_pages_are_unavailable(self):
        for path in (
            "/accounts/login/",
            "/accounts/register/",
            "/accounts/order-history/",
            "/accounts/cart/",
            "/product/wishlist/",
            "/product/product-reviews/",
        ):
            with self.subTest(path=path):
                self.assertEqual(self.client.get(path).status_code, 404)

    def test_admin_login_and_catalogue_remain_available(self):
        category = Category.objects.create(category_name="Whey Protein")
        product = Product.objects.create(
            product_name="NitroTech",
            category=category,
            product_desription="Whey protein powder.",
        )

        self.assertEqual(self.client.get("/admin/login/").status_code, 200)
        self.assertEqual(self.client.get("/").status_code, 200)
        response = self.client.get(f"/product/{product.slug}/")
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "Sign in to Write a Review")
        self.assertEqual(self.client.post(f"/product/{product.slug}/").status_code, 405)


class DesignSystemTests(TestCase):
    @override_settings(DEBUG=True)
    def test_preview_renders_without_catalogue_data(self):
        response = self.client.get('/design-system/')

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Sardar Ji Supplement Wale')
        self.assertContains(response, 'Whey Protein Blend')
        self.assertContains(response, 'Image coming soon')
        self.assertNotContains(response, 'In stock')
        self.assertNotContains(response, 'Low stock')
        self.assertNotContains(response, 'Out of stock')

    @override_settings(DEBUG=False)
    def test_preview_is_hidden_in_production(self):
        self.assertEqual(self.client.get('/design-system/').status_code, 404)

    @override_settings(
        DEBUG=True,
        STORE_WHATSAPP_NUMBER='+91 98765 43210',
        STORE_INSTAGRAM_URL='https://instagram.com/example_store/',
        STORE_LOGO_STATIC_PATH='images/favicon.svg',
        STORE_LOCATION='Example storefront address',
    )
    def test_contact_links_come_from_settings(self):
        response = self.client.get('/design-system/')

        self.assertContains(response, 'https://wa.me/919876543210')
        self.assertContains(response, 'https://instagram.com/example_store/')
        self.assertContains(response, '/static/images/favicon.svg')
        self.assertContains(response, 'Example storefront address')


class HomepageTests(TestCase):
    def make_variant(self, product, sku, price=Decimal('1799.00'), stock=5, active=True):
        return ProductVariant.objects.create(
            product=product,
            sku=sku,
            size_weight='300 g',
            flavour=sku,
            mrp=Decimal('1999.00'),
            selling_price=price,
            purchase_price=Decimal('1000.00'),
            stock_quantity=stock,
            is_active=active,
        )

    def test_empty_catalogue_has_a_useful_homepage(self):
        response = self.client.get('/')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content.count(b'<h1'), 1)
        self.assertContains(response, 'Catalogue coming soon')
        self.assertContains(response, 'Shop supplements')
        self.assertContains(response, '/static/images/sardar-ji-supplement-wale-logo.webp')
        self.assertNotContains(response, 'Featured supplements')
        self.assertNotContains(response, 'Shop by brand')

    @override_settings(
        STORE_WHATSAPP_NUMBER='+91 98765 43210',
        STORE_CITY='Kanpur',
        STORE_CONTACT_NUMBER='+91 81234 56789',
        STORE_LOCATION='Example Road, Kanpur',
        STORE_MAP_URL='https://maps.google.com/?q=Kanpur',
    )
    def test_homepage_uses_active_catalogue_data_and_store_settings(self):
        category = Category.objects.create(category_name='Creatine')
        Category.objects.create(category_name='Hidden', is_active=False)
        brand = Brand.objects.create(name='Demo Nutrition')
        Brand.objects.create(name='Hidden Brand', is_active=False)
        product = Product.objects.create(
            product_name='Creatine Monohydrate', category=category, brand=brand,
            product_desription='Creatine powder.', is_featured=True,
        )
        self.make_variant(product, 'INACTIVE', price=Decimal('999.00'), active=False)
        self.make_variant(product, 'AVAILABLE', stock=2)
        self.make_variant(product, 'HIGHER-PRICE', price=Decimal('1899.00'), stock=0)
        ProductImage.objects.create(
            product=product, image_url='https://example.com/creatine.jpg', is_primary=True,
        )
        ProductImage.objects.create(product=product, image_url='https://example.com/other.jpg')
        Product.objects.create(
            product_name='Not featured', category=category,
            product_desription='Other.', is_featured=False,
        )
        Product.objects.create(
            product_name='No active variants', category=category,
            product_desription='Other.', is_featured=True,
        )

        response = self.client.get('/')

        self.assertContains(response, 'Creatine Monohydrate')
        self.assertContains(response, 'Demo Nutrition')
        self.assertContains(response, '₹1,799')
        self.assertContains(response, '₹1,999')
        self.assertContains(response, '10% off')
        self.assertNotContains(response, 'Low stock')
        self.assertContains(response, 'https://example.com/creatine.jpg')
        self.assertNotContains(response, 'https://example.com/other.jpg')
        self.assertContains(response, '/catalogue/?category=creatine#products')
        self.assertContains(response, '/catalogue/?brand=demo-nutrition#products')
        self.assertContains(response, 'https://wa.me/919876543210')
        self.assertContains(response, 'tel:918123456789')
        self.assertContains(response, 'https://maps.google.com/?q=Kanpur')
        self.assertNotContains(response, 'Not featured')
        self.assertNotContains(response, 'No active variants')
        self.assertNotContains(response, 'Hidden Brand')

    def test_featured_product_without_image_uses_fallback(self):
        category = Category.objects.create(category_name='Protein')
        product = Product.objects.create(
            product_name='Protein Blend', category=category,
            product_desription='Protein powder.', is_featured=True,
        )
        self.make_variant(product, 'PROTEIN-1')

        response = self.client.get('/')

        self.assertContains(response, 'Protein Blend')
        self.assertContains(response, 'Image coming soon')
        self.assertNotContains(response, 'In stock')

    def test_featured_products_are_limited_without_per_card_queries(self):
        category = Category.objects.create(category_name='Protein')
        brand = Brand.objects.create(name='Demo Nutrition')
        for number in range(10):
            product = Product.objects.create(
                product_name=f'Product {number:02}', category=category, brand=brand,
                product_desription='Description.', is_featured=True,
            )
            self.make_variant(product, f'SKU-{number}-A')
            self.make_variant(product, f'SKU-{number}-B', price=Decimal('1899.00'), stock=0)
            ProductImage.objects.create(product=product, image_url=f'https://example.com/{number}.jpg')

        with CaptureQueriesContext(connection) as queries:
            response = self.client.get('/')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content.count(b'class="product-card"'), 8)
        self.assertLessEqual(len(queries), 5)

    def test_more_than_eight_categories_and_brands_have_browse_links(self):
        for number in range(9):
            Category.objects.create(category_name=f'Category {number}')
            Brand.objects.create(name=f'Brand {number}')

        response = self.client.get('/')

        self.assertContains(response, 'View all categories')
        self.assertContains(response, 'View all brands')
        self.assertNotContains(response, 'Category 8')
        self.assertNotContains(response, 'Brand 8')


@override_settings(STORE_PREVIEW=False)
class InteractiveCatalogueTests(TestCase):
    def setUp(self):
        self.whey = Category.objects.create(category_name="Whey")
        self.minerals = Category.objects.create(category_name="Minerals")
        self.brand = Brand.objects.create(name="Store brand")
        self.product = Product.objects.create(
            product_name="Whey Blend", category=self.whey, brand=self.brand, price=4900,
        )
        self.variant = ProductVariant.objects.create(
            product=self.product, size_weight="1 kg", flavour="Chocolate", sku="W-1",
            selling_price=1699, mrp=1999, stock_quantity=2, purchase_price=1234,
        )
        self.legacy = Product.objects.create(product_name="Zinc", category=self.minerals, price=250)

    def test_combined_categories_and_price_order(self):
        params = {"category": [self.whey.slug, self.minerals.slug], "sort": "priceAsc"}
        response = self.client.get("/catalogue/", params)
        self.assertEqual(list(response.context["products"]), [self.legacy, self.product])
        self.assertNotContains(response, "Check availability")
        response = self.client.get("/catalogue/", {**params, "stock": "1"})
        self.assertEqual(list(response.context["products"]), [self.legacy, self.product])
        response = self.client.get("/catalogue/", {**params, "brand": self.brand.slug, "q": "choc"})
        self.assertEqual(list(response.context["products"]), [self.product])

    def test_variant_specific_search_and_htmx_results(self):
        other = ProductVariant.objects.create(
            product=self.product, size_weight="2 kg", flavour="Vanilla", sku="W-2",
            selling_price=3299, mrp=3499, stock_quantity=0, purchase_price=2500,
        )
        response = self.client.get("/catalogue/?q=Vanilla", HTTP_HX_REQUEST="true")
        self.assertContains(response, f"?variant={other.pk}")
        self.assertContains(response, "₹3,299")
        self.assertNotContains(response, "<header")
        self.assertContains(self.client.get("/catalogue/?q=Vanilla&stock=1"), "Whey Blend")

    @override_settings(STORE_WHATSAPP_NUMBER="+91 98765 43210")
    def test_direct_enquiry_without_stock_or_quantity_features(self):
        self.assertEqual(self.client.get("/enquiry-items/").status_code, 404)
        for path in ("/", "/catalogue/", f"/product/{self.product.slug}/"):
            response = self.client.get(path)
            for token in ("purchase_price", "1234.00", '"stock"', "In stock", "Add to list",
                          "Quantity", "My list", "Check availability", 'name="stock"', "data-add"):
                self.assertNotContains(response, token)
        self.assertContains(response, "Enquire on WhatsApp")
        self.assertContains(response, "https://wa.me/919876543210")
        self.assertContains(response, "1699.00")
        self.variant.is_active = False
        self.variant.save()
        self.assertNotContains(self.client.get("/catalogue/"), "Whey Blend")
        self.assertNotContains(self.client.get(f"/product/{self.product.slug}/"), "1699.00")

    def test_inactive_brand_hides_details(self):
        self.brand.is_active = False
        self.brand.save()
        self.assertEqual(self.client.get(f"/product/{self.product.slug}/").status_code, 404)
        self.assertNotContains(self.client.get("/catalogue/"), "Whey Blend")

    @override_settings(DEBUG=True, STORE_PREVIEW=True)
    def test_local_examples_are_unsaved_and_debug_only(self):
        self.assertContains(self.client.get("/"), "Gold Standard 100% Whey")
        self.assertEqual(Product.objects.count(), 2)
        with override_settings(DEBUG=False):
            self.assertEqual(self.client.get("/product/sample-whey/").status_code, 404)
            self.assertNotContains(self.client.get("/"), "Gold Standard 100% Whey")
