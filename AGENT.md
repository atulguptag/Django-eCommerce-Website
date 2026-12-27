# Sardar Ji Supplement Wale — Codex Instructions

## Project

This repository powers the website for **Sardar Ji Supplement Wale**, a supplement retail store.

Read `docs/PROJECT_BRIEF.md` before making product, architecture, database, frontend, or UX changes.

## Primary Engineering Goals

1. Keep the application Python/Django-first.
2. Keep the code understandable and maintainable.
3. Prefer server-rendered Django templates over React.
4. Use Tailwind CSS for the customer-facing UI.
5. Use HTMX for interactions that otherwise require significant JavaScript.
6. Avoid adding React, Next.js, Vue, Node backend frameworks, or other frontend frameworks unless explicitly requested.
7. Minimize custom JavaScript.
8. Build mobile-first and ensure all customer pages work well on phones, tablets, and desktops.
9. Preserve Django Admin as the primary administration interface unless specifically asked to replace it.
10. Do not introduce unnecessary services or dependencies.

## Target Stack

* Python
* Django
* Django Templates
* Tailwind CSS
* HTMX
* PostgreSQL
* Cloudflare R2 for media/product images
* Railway for Django/PostgreSQL hosting initially
* Cloudflare for DNS/CDN/SSL

## Architecture Rules

Keep business logic in Django models/services rather than templates.

Use Django ORM instead of raw SQL unless raw SQL has a clear performance justification.

Use environment variables for secrets and environment-specific configuration.

Never commit:

* passwords
* API keys
* SECRET_KEY values
* database credentials
* Cloudflare credentials
* payment gateway secrets

Production should use PostgreSQL.

Product media should be storage-backend agnostic so Cloudflare R2 can be used in production.

## Frontend Rules

Customer-facing pages must be:

* mobile-first
* responsive
* accessible
* fast
* SEO-friendly
* visually consistent

Brand visual direction:

* charcoal / near-black
* orange
* white
* clean modern typography
* generous spacing
* premium fitness/supplement aesthetic
* product imagery should remain the visual focus

Do not make the interface visually crowded.

Prefer reusable Django partial templates/components for:

* product cards
* category cards
* brand cards
* price displays
* stock badges
* buttons
* navigation
* search
* filters

Use HTMX when appropriate for:

* live product search
* filters
* pagination
* variant changes
* small partial page updates

## Product/Data Requirements

The store sells supplements where one product can have multiple variants.

Do not model every size/flavour combination as an unrelated product.

Expected core entities include:

* Category
* Brand
* Product
* ProductVariant
* ProductImage
* InventoryTransaction

A Product contains common information such as:

* name
* slug
* brand
* category
* description
* active status
* featured status

A ProductVariant contains information such as:

* product
* SKU
* size/weight
* flavour
* MRP
* selling price
* purchase price (admin-only)
* stock quantity
* active status

Inventory changes should be auditable rather than silently overwriting values where practical.

## V1 Scope

The initial release is a catalogue website.

V1 requires:

* homepage
* category browsing
* brand browsing
* product listing
* product detail page
* search
* product images
* MRP
* selling price
* discount display
* stock availability
* size/flavour variants
* WhatsApp enquiry/order button
* Instagram link
* store contact information
* store location
* Django admin for catalogue/inventory management

V1 does NOT require:

* customer accounts
* checkout
* cart
* online payments
* shipping automation
* customer order history

Existing repository functionality for these features should not drive the architecture of V1. Disable or isolate unnecessary functionality rather than coupling new work to it.

## Future Compatibility

Do not design V1 in a way that prevents adding later:

* shopping cart
* Razorpay/Cashfree
* online checkout
* orders
* GST invoices
* Shiprocket/Delhivery integration
* Django REST Framework API
* Flutter Android/iOS application

The future mobile app should be able to consume the same Django backend and database.

## Quality Expectations

Before completing a task:

1. Review related existing code.
2. Avoid unnecessary rewrites.
3. Add/update migrations when models change.
4. Run Django system checks.
5. Run relevant tests.
6. Add tests for important business logic.
7. Verify mobile and desktop responsive behaviour when changing frontend templates.
8. Report files changed and any migration/configuration steps required.

Prefer small, reviewable changes instead of rebuilding the entire system in one task.
