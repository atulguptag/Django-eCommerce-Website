# Sardar Ji Supplement Wale — Project Brief

## Business

**Sardar Ji Supplement Wale** is a supplement retail store.

The purpose of the website is initially to provide customers with a clean, modern digital catalogue where they can discover supplements, compare prices and variants, check availability, and contact the store to order.

This is not initially intended to be a complicated e-commerce platform.

## Primary Users

### Customer

Customers should be able to quickly:

1. Discover products.
2. Browse categories.
3. Browse brands.
4. Search for a supplement.
5. View product details.
6. Select/view size and flavour variants.
7. See MRP and store selling price.
8. See whether the product is available.
9. Contact the store through WhatsApp.
10. Find Instagram/contact/store-location information.

### Administrator

The store administrator must be able to manage the catalogue without touching code.

Use Django Admin initially.

Admin must be able to:

* create products
* edit products
* deactivate products
* manage brands
* manage categories
* upload/manage product images
* create variants
* change MRP
* change selling price
* manage purchase price
* manage inventory
* identify low-stock products
* identify out-of-stock products
* mark featured products

## Product Structure

Supplement products commonly have variants.

Example:

MuscleTech NitroTech

* 1.8 KG

  * Milk Chocolate
  * Vanilla
  * Cookies & Cream

* 4 KG

  * Milk Chocolate
  * Vanilla

Each variant can have its own:

* SKU
* MRP
* selling price
* purchase price
* inventory quantity
* availability

Do not represent all of these variants as unrelated products.

## Suggested Categories

The category system must be admin-configurable.

Initial examples include:

* Whey Protein
* Protein Blends
* Mass Gainer
* Creatine
* Pre-Workout
* BCAA / EAA
* Amino Acids
* Vitamins & Minerals
* Fish Oil / Omega
* Collagen
* Protein Snacks
* Shakers
* Gym Accessories
* Other Supplements

These are initial examples only; categories must not be hard-coded.

## Customer Website

### Homepage

The homepage should contain roughly:

* responsive navigation
* brand/logo
* search
* hero section
* category shortcuts
* featured/best-selling products
* shop-by-brand section
* trust/authenticity messaging
* WhatsApp CTA
* Instagram CTA
* contact/location section
* footer

Avoid excessive banners and visual clutter.

## Product Listing

Provide:

* search
* category filter
* brand filter
* price filtering where useful
* availability filtering
* sorting
* responsive product grid

Suggested grid behaviour:

* mobile: 2 product cards per row where screen width permits
* tablet: 3
* desktop: 4 or more depending on available width

Product cards should clearly show:

* image
* brand
* name
* primary size/variant indication where appropriate
* MRP
* selling price
* discount
* availability

## Product Detail

Product detail pages should show:

* image gallery
* product name
* brand
* category
* description
* selectable size
* selectable flavour
* MRP
* selling price
* discount
* stock status
* WhatsApp order/enquiry button
* related products

Variant switching should feel fast and should not require a full page reload if HTMX can handle it cleanly.

## WhatsApp Ordering

V1 uses WhatsApp instead of checkout.

When the customer clicks the WhatsApp button, generate a useful pre-filled message containing information such as:

"Hi Sardar Ji Supplement Wale, I am interested in MuscleTech NitroTech, 1.8 KG, Milk Chocolate listed at ₹5,499. Please confirm availability."

The WhatsApp number must come from configuration rather than being hard-coded throughout templates.

## Responsive UX

There will be one responsive website for both phone and laptop.

Do not create separate mobile and desktop applications.

Mobile experience is particularly important.

Requirements:

* mobile-first layouts
* touch-friendly buttons
* readable text
* minimal horizontal scrolling
* fast-loading optimized images
* sticky/mobile-friendly navigation
* mobile filter drawer where appropriate
* large enough interactive targets
* responsive product galleries

## Visual Identity

Brand:
**Sardar Ji Supplement Wale**

Primary visual direction:

* charcoal / black
* orange
* white

Style:

* modern
* clean
* premium
* fitness-oriented
* trustworthy
* minimal
* image-forward

Avoid:

* overly bright multicolour layouts
* crowded screens
* outdated Bootstrap-style appearance
* excessive gradients
* excessive animation

Subtle transitions and hover effects are acceptable.

## Technical Architecture

### Application

Python + Django

### Frontend

Django templates + Tailwind CSS + HTMX.

Avoid React for V1.

### Database

Development may use SQLite temporarily if necessary.

Production must use PostgreSQL.

### Media

Cloudflare R2 should eventually store product images/media through an S3-compatible Django storage backend.

### Deployment

Target:

Cloudflare

* DNS
* CDN where applicable
* SSL

Railway

* Django application
* PostgreSQL

Cloudflare R2

* product/media images

### Administration

Django Admin.

The admin interface does not need the same level of visual customization as the customer storefront.

Functionality and speed are more important for admin.

## SEO and Performance

Use server-rendered pages.

Include appropriate:

* titles
* meta descriptions
* semantic HTML
* product URLs/slugs
* alt text
* canonical URLs where necessary

Optimize product images.

Use lazy-loading below the fold where appropriate.

Avoid unnecessary JavaScript and dependencies.

## Security

Never expose credentials in source code.

Use environment variables.

Production must have:

* DEBUG=False
* secure SECRET_KEY handling
* correct ALLOWED_HOSTS
* appropriate CSRF configuration
* HTTPS
* secure cookies where applicable
* image/file validation
* authorization around admin operations

## V1 Non-Goals

Do not prioritize building:

* cart
* checkout
* customer accounts
* customer dashboard
* payment gateway
* shipping integration
* loyalty program
* recommendation AI
* native mobile app

unless explicitly requested.

## Future Roadmap

Future versions may introduce:

1. Cart.
2. Checkout.
3. Razorpay or Cashfree.
4. Customer accounts.
5. Online order management.
6. Automatic inventory deduction.
7. GST invoice generation.
8. Shipping integrations.
9. Django REST Framework.
10. Flutter Android/iOS application.

The architecture should allow these additions without replacing the core Django database.
