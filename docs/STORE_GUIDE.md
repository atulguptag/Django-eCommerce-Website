# Sardar Ji Supplement Wale

The public catalogue lets customers compare prices and send a WhatsApp enquiry for an individual product. There is no checkout or payment. Inventory records stay private.

Preview the [desktop layout](../Screenshots/store-desktop.webp) or [phone layout](../Screenshots/store-mobile.webp).

## 1. Open the store on this Mac

If the server is already running, open [the homepage](http://127.0.0.1:8000/), [the catalogue](http://127.0.0.1:8000/catalogue/) or [Django Admin](http://127.0.0.1:8000/admin/).

To start it again, open Terminal and run these commands.

```sh
cd /Users/nitinsingh/Desktop/Sardarjisupplementwale/sardarji-supplement-wale-store
.venv/bin/python manage.py runserver 127.0.0.1:8000
```

Leave that Terminal window open. Press Control+C there to stop the server. If the port is busy, try opening the homepage first. To run a second copy, change 8000 to 8001 in the command and the browser address. Localhost is visible only on your Mac.

## 2. Check the preview

1. Open **All products**. Select several categories, expand **Brands**, or search by flavour. The filters combine categories with OR and then apply the other filters. The price sort uses the displayed pack.
2. Open **View details** and choose a size and flavour. The displayed price updates immediately.
3. Select **Enquire on WhatsApp**. The draft includes the product, chosen option and displayed price. The customer reviews and sends it in WhatsApp.

The current Mac has six optional examples enabled alongside the shop’s Rule One product. The sample prices are fictional. These examples are created in memory, marked **Sample** and excluded when debug mode is off. They do not appear in Admin. The banner and sample packs use generated marketing illustrations. Check the artwork and replace it with your own approved product photos as needed.

To see only your shop data, open the hidden `.env` file in the project folder. Use Command+Shift+. in Finder to show hidden files. Set `STORE_PREVIEW=False`, save and restart the server. Keep `DEBUG=True` for normal local development. You can also run a separate preview of the real inventory without editing any files.

```sh
STORE_PREVIEW=False .venv/bin/python manage.py runserver 127.0.0.1:8001
```

## 3. Add products and edit prices

Open [the admin dashboard](http://127.0.0.1:8000/admin/) and sign in with your existing administrator account. The dashboard shows only saved products. The counts across the top link to published and hidden products. You can search by name, brand or SKU, or filter by category and visibility. When signed in as staff, you can also use **Manage store** in the store footer.

See the [phone dashboard](../Screenshots/admin-mobile.webp) and the [product editor](../Screenshots/admin-product.webp). Screenshots use a temporary test account.

### Add a product

1. Select **Add product**. Enter a name and choose a category. Use the green plus beside the category or brand selector to create an entry. Brand and description are optional.
2. Keep **Is active** checked to show the product. Select **Is featured** to prioritise it on the homepage, which shows up to eight products.
3. Under **Product variants**, enter your selling price in rupees. If you leave MRP blank, it defaults to the selling price. A higher MRP displays a discount. The selling price must be positive and cannot exceed MRP.
4. Optionally add a pack size and flavour. For additional sizes or flavours, choose **Add another Product variant** and enter a price for each combination. Keep **Show this option** checked for the ones you want customers to see.
5. Under **Product images**, upload a product photo. If you add several images, mark the main one **Is primary**. The preview updates as you type and select a photo.
6. Click **Save product** or **Save** at the bottom. Refresh the [catalogue](http://127.0.0.1:8000/catalogue/) to check the result.

### Change prices or hide a product

Click the selling price on the dashboard to jump to the price fields, or click **Edit** to open all fields. Update the price and MRP for the right option and save. To hide the whole product, uncheck **Is active** and save. Products also need an active category, an active brand if assigned and a visible price option. Inventory counts do not affect what customers see.

New options receive an automatic SKU. A missing pack size defaults to “Standard”. Private purchase costs and inventory quantities start at zero for new options. Existing costs and counts are preserved. To maintain these private fields, use **Manage catalogue → Product variants**.

The original Rule One product uses its existing ₹8,900 price. The editor pre-fills this price. Its first save creates a price option, so you can add size and flavour details. The original “Protine” category displays as “Whey Protein” on the store. You can correct its name under **Categories** while keeping its current slug.

### Account access

If you need to reset a password, run the following in the project folder, replacing YOUR_USERNAME with your administrator username.

```sh
.venv/bin/python manage.py changepassword YOUR_USERNAME
```

For a new installation without an administrator, run `.venv/bin/python manage.py createsuperuser` and follow the prompts.

## 4. Change contact details and design

Edit the existing entries in `.env`. Keep this file private. Restart the server after changing settings.

| Setting | What to enter |
| --- | --- |
| STORE_WHATSAPP_NUMBER | Country code followed by the WhatsApp number, digits only. Use 91 before the ten-digit Indian number. |
| STORE_NAME, STORE_CITY | Business name and city |
| STORE_CONTACT_NUMBER | Optional public phone number for calls |
| STORE_LOCATION, STORE_MAP_URL | Address and directions link |
| STORE_INSTAGRAM_URL | Full Instagram profile URL |

For design changes, open the project folder in Visual Studio Code using **File → Open Folder**.

| To change | Edit |
| --- | --- |
| Homepage text, banner and sections | `templates/home/index.html` |
| Main banner photo | `static/images/fuel.webp` |
| Logo, menu and contact links | `templates/site/` |
| Colours, fonts, spacing and mobile layouts | `static/css/store.css` |
| Search and filters | `templates/home/catalogue.html` and `products/catalogue.py` |
| Product cards and product pages | `templates/components/store_grid.html` and `templates/product/product.html` |
| WhatsApp message wording | `static/js/store.js` in the productDetail function |
| Admin dashboard and editor | `templates/admin/`, `products/admin_site.py`, `products/admin.py`, `static/css/admin-store.css` and `static/js/admin-product.js` |
| Local examples only | `products/preview.py` |

Save and reload the browser. Try Command+Shift+R if old CSS or JavaScript appears. Django reloads Python changes automatically. Everyday changes to the files above need no Node installation or build step. The original Tailwind utilities are in `static/css/site.css`. To add new utility classes, see [the Tailwind notes](FRONTEND.md).

## 5. Verify changes and prepare for launch

```sh
.venv/bin/python manage.py check
.venv/bin/python manage.py test
```

Check the store on a phone and laptop. Test the WhatsApp draft for one product and verify the recipient. Confirm prices, visibility, store location, photos and public contact details.

For public hosting, follow the [Railway production guide](RAILWAY.md). The server uses PostgreSQL, Gunicorn and WhiteNoise. Keep your local database and .env file private. Production uploads are temporary until you add persistent storage.

## Setting up a fresh copy

Skip this section on the current Mac. For a new checkout, use Python 3.12 from the project directory. Create .env from the example only when the file does not exist.

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
cp -n .env.example .env
.venv/bin/python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Save the generated value as SECRET_KEY in .env, within single quotes. Fill in STORE_WHATSAPP_NUMBER and your store settings. Then run the following commands.

```sh
.venv/bin/python manage.py migrate
.venv/bin/python manage.py createsuperuser
.venv/bin/python manage.py runserver
```

A fresh database starts empty. To transfer an existing shop, back up its database and uploaded files in `public/media/` together before moving them.
