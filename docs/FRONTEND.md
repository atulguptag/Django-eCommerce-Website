# Storefront Frontend

For the active storefront, use the [editing guide](STORE_GUIDE.md). The shared base loads the Tailwind foundation first, then the editable shop theme from `static/css/store.css`. HTMX 2.0.8 handles catalogue updates. The browser runs `static/js/store.js` for the product gallery, variant selection and direct WhatsApp links. Fonts and browser scripts are served locally.

The customer-facing design system uses Django templates and Tailwind CSS v4.3.3. The compiled, minified stylesheet is committed at `static/css/site.css`; Django serves it through `{% static %}`. Node and npm are not required.

## Install the Tailwind CLI

Download the [standalone Tailwind CLI](https://tailwindcss.com/blog/standalone-cli) for your platform from the [v4.3.3 release](https://github.com/tailwindlabs/tailwindcss/releases/tag/v4.3.3). For macOS Apple Silicon:

```sh
curl --fail --location --output /private/tmp/tailwindcss https://github.com/tailwindlabs/tailwindcss/releases/download/v4.3.3/tailwindcss-macos-arm64
chmod +x /private/tmp/tailwindcss
```

For another OS, use the matching release asset and set `TAILWIND_BIN` to its path. Keep the CLI binary outside the repository.

## Build CSS

From the repository root:

```sh
TAILWIND_BIN=/private/tmp/tailwindcss sh scripts/build_css.sh --watch
```

The production build is minified:

```sh
TAILWIND_BIN=/private/tmp/tailwindcss sh scripts/build_css.sh
python manage.py collectstatic --noinput
```

The source is `assets/css/site.css`. It scans Django templates under `templates/`. Commit the resulting `static/css/site.css` after changing classes or tokens. No Tailwind CDN is used.

## Preview

With `DEBUG=True`, open `/design-system/` to review typography, colours, actions, cards, prices and empty states. The route returns 404 when `DEBUG=False`. The preview uses sample data and does not require catalogue records.
