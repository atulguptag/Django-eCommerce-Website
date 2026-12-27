from decimal import Decimal

from django.core.exceptions import ValidationError
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse

from .models import Brand, Category, InventoryTransaction, Product, ProductImage, ProductVariant


class ProductVariantModelTests(TestCase):
    def setUp(self):
        self.category = Category.objects.create(category_name="Whey Protein")
        self.brand = Brand.objects.create(name="MuscleTech")
        self.product = Product.objects.create(
            product_name="NitroTech",
            category=self.category,
            brand=self.brand,
            product_desription="Whey protein powder.",
        )

    def create_variant(self, **overrides):
        data = {
            "product": self.product,
            "sku": "MT-NITRO-18-CHOC",
            "size_weight": "1.8 KG",
            "flavour": "Milk Chocolate",
            "mrp": Decimal("6499.00"),
            "selling_price": Decimal("5499.00"),
            "purchase_price": Decimal("4200.00"),
            "stock_quantity": 5,
        }
        data.update(overrides)
        return ProductVariant.objects.create(**data)

    def test_product_uses_active_variant_for_catalogue_price_and_stock(self):
        variant = self.create_variant()

        self.assertEqual(self.product.primary_variant, variant)
        self.assertEqual(self.product.display_selling_price, Decimal("5499.00"))
        self.assertEqual(self.product.display_mrp, Decimal("6499.00"))
        self.assertTrue(self.product.is_in_stock)
        self.assertEqual(self.product.discount_percentage, 15)

    def test_variant_selling_price_cannot_exceed_mrp(self):
        variant = ProductVariant(
            product=self.product,
            sku="MT-NITRO-18-VAN",
            size_weight="1.8 KG",
            flavour="Vanilla",
            mrp=Decimal("5000.00"),
            selling_price=Decimal("5500.00"),
            purchase_price=Decimal("4000.00"),
            stock_quantity=2,
        )

        with self.assertRaises(ValidationError):
            variant.full_clean()

    def test_inventory_adjustment_updates_stock_and_records_quantity_after(self):
        variant = self.create_variant(stock_quantity=2)

        transaction = variant.adjust_stock(
            3,
            transaction_type=InventoryTransaction.PURCHASE,
            reference="PO-1",
        )

        variant.refresh_from_db()
        self.assertEqual(variant.stock_quantity, 5)
        self.assertEqual(transaction.quantity, 3)
        self.assertEqual(transaction.quantity_after, 5)
        self.assertEqual(transaction.reference, "PO-1")

    def test_inventory_adjustment_cannot_make_stock_negative(self):
        variant = self.create_variant(stock_quantity=2)

        with self.assertRaises(ValidationError):
            variant.adjust_stock(-3, transaction_type=InventoryTransaction.DAMAGE)

        variant.refresh_from_db()
        self.assertEqual(variant.stock_quantity, 2)
        self.assertEqual(variant.inventory_transactions.count(), 0)

    def test_product_image_prefers_storage_file_but_supports_existing_url(self):
        image = ProductImage.objects.create(
            product=self.product,
            image_url="https://example.com/nitrotech.jpg",
            is_primary=True,
        )

        self.assertEqual(image.display_url, "https://example.com/nitrotech.jpg")
        self.assertEqual(self.product.primary_image_url, "https://example.com/nitrotech.jpg")


class CatalogueAdminTests(TestCase):
    def setUp(self):
        self.admin_user = get_user_model().objects.create_superuser(
            username="catalogue-admin",
            email="admin@example.com",
            password="test-password",
        )
        self.client.force_login(self.admin_user)

    def test_admin_dashboard_focuses_on_catalogue_models(self):
        response = self.client.get(reverse("admin:index"))

        self.assertContains(response, "Sardar Ji Catalogue Admin")
        self.assertContains(response, "Catalogue management")
        for model_name in (
            "Brands",
            "Categories",
            "Products",
            "Product variants",
            "Product images",
            "Inventory transactions",
        ):
            with self.subTest(model_name=model_name):
                self.assertContains(response, model_name)

        for legacy_name in (
            "Profiles",
            "Carts",
            "Orders",
            "Wishlists",
            "Product reviews",
            "Coupons",
            "Color variants",
            "Size variants",
            "Shipping addresses",
            "Groups",
        ):
            with self.subTest(model_name=legacy_name):
                self.assertNotContains(response, legacy_name)

    def test_product_add_form_has_clear_fields_and_catalogue_inlines(self):
        response = self.client.get(reverse("admin:products_product_add"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Product details")
        self.assertContains(response, "Storefront visibility")
        self.assertContains(response, "Description")
        self.assertContains(response, "Show in the featured products section")
        self.assertContains(response, "Product variants")
        self.assertContains(response, "Product images")
        self.assertNotContains(response, "Legacy fields")

    def test_product_visibility_bulk_actions(self):
        category = Category.objects.create(category_name="Protein")
        product = Product.objects.create(
            product_name="Protein Blend",
            category=category,
            product_desription="Protein powder.",
            is_active=False,
            is_featured=False,
        )
        change_list_url = reverse("admin:products_product_changelist")

        self.client.post(change_list_url, {
            "action": "mark_active",
            "_selected_action": [product.pk],
        })
        self.client.post(change_list_url, {
            "action": "mark_featured",
            "_selected_action": [product.pk],
        })

        product.refresh_from_db()
        self.assertTrue(product.is_active)
        self.assertTrue(product.is_featured)


class StoreEditorTests(TestCase):
    def setUp(self):
        self.staff = get_user_model().objects.create_superuser(username="owner")
        self.client.force_login(self.staff)
        self.category = Category.objects.create(category_name="Protein")
        self.add_url = reverse("admin:products_product_add")
        self.data = {
            "category": self.category.pk, "product_name": "Vanilla Whey", "is_active": "on",
            "product_variants-TOTAL_FORMS": "1", "product_variants-INITIAL_FORMS": "0",
            "product_variants-0-selling_price": "1499.50", "product_variants-0-is_active": "on",
            "product_images-TOTAL_FORMS": "1", "product_images-INITIAL_FORMS": "0",
            "product_images-0-sort_order": "0", "_save": "Save",
        }

    def test_dashboard_requires_admin_access(self):
        self.client.logout()
        self.assertEqual(self.client.get("/admin/").status_code, 302)
        self.assertEqual(self.client.post(self.add_url, self.data).status_code, 302)
        staff = get_user_model().objects.create_user(username="assistant", is_staff=True)
        self.client.force_login(staff)
        self.assertNotContains(self.client.get("/admin/"), "Add product")
        self.assertEqual(self.client.post(self.add_url, self.data).status_code, 403)
        self.assertFalse(Product.objects.exists())

    def test_can_publish_with_price_only_and_edit_without_changing_private_data(self):
        self.assertRedirects(self.client.post(self.add_url, self.data), reverse("admin:index"))
        variant = ProductVariant.objects.get()
        self.assertEqual(variant.mrp, Decimal("1499.50"))
        self.assertTrue(variant.sku)
        self.assertContains(self.client.get("/catalogue/"), "₹1,499.50")
        variant.purchase_price = 800
        variant.stock_quantity = 10
        variant.save()
        data = {
            **self.data,
            "product_variants-INITIAL_FORMS": "1", "product_variants-0-uid": variant.pk,
            "product_variants-0-size_weight": "1 kg", "product_variants-0-selling_price": "1299",
            "product_variants-0-mrp": "1599",
        }
        url = reverse("admin:products_product_change", args=[variant.product_id])
        self.assertRedirects(self.client.post(url, data), reverse("admin:index"))
        variant.refresh_from_db()
        self.assertEqual((variant.selling_price, variant.purchase_price, variant.stock_quantity), (1299, 800, 10))
        self.assertContains(self.client.get("/catalogue/"), "₹1,299")

    def test_invalid_prices_do_not_create_products(self):
        for price in ("", "0", "-2", "2000"):
            response = self.client.post(self.add_url, {
                **self.data, "product_variants-0-mrp": "1500", "product_variants-0-selling_price": price,
            })
            self.assertContains(response, "errorlist")
            self.assertFalse(Product.objects.exists())

    def test_dashboard_search_and_public_visibility(self):
        Product.objects.create(product_name="Unpriced", category=self.category)
        legacy = Product.objects.create(product_name="Whey", category=self.category, price=8900)
        response = self.client.get("/admin/")
        self.assertEqual((response.context["published"], response.context["hidden"]), (1, 1))
        response = self.client.get("/admin/?q=Whey&visibility=published", HTTP_HX_REQUEST="true")
        self.assertContains(response, "₹8,900")
        self.assertNotContains(response, "Unpriced")
        url = reverse("admin:products_product_change", args=[legacy.pk])
        self.assertContains(self.client.get(url), 'value="8900"')
