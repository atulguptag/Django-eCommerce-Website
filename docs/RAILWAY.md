# Publish Sardar Ji Supplement Wale on Railway

Railway hosts the web app and PostgreSQL and provides a [public HTTPS domain](https://docs.railway.com/networking/public-networking). Check the costs of both services and backups before starting. You can use the generated domain without buying a domain or managing a server.

Production starts with an empty catalogue and no staff accounts. Local products, prices, photos, and logins stay on your Mac. For durable photos with the current setup, use **Image URL** with a permanent HTTPS link in the product editor. Files uploaded directly on Railway live in temporary container storage and can disappear on the next deployment. Keep your originals. Database backups include image links and filenames only.

## 1. Check and publish the code

From Terminal on this Mac, check the current branch, changes and repository destination.

```sh
cd /Users/nitinsingh/Desktop/Sardarjisupplementwale/sardarji-supplement-wale-store
git status --short --branch
git remote -v
.venv/bin/python manage.py check
.venv/bin/python manage.py test
```

The current branch is `main`. Review all the changes, including earlier storefront edits. The following commands stage the whole project except ignored files.

```sh
git add -- .
git diff --cached --stat
git diff --cached --check
```

Check that you want every staged file. Keep `.env`, database files, uploaded images, credentials and backups private. The blank `.env.example` is safe to include. Use `git restore --staged -- PATH` to unstage an unwanted file while keeping your working copy.

```sh
git commit -m "Prepare Django storefront for Railway production"
```

Choose **one** destination. If you own the existing `origin` and the URL is correct, run this command.

```sh
git push -u origin main
```

For a different destination, create an empty private GitHub repository without an initial README. Replace the two placeholders below. This preserves the existing `origin`. A push includes the branch's commit history, so review that history before sharing the repository.

```sh
git remote add production https://github.com/YOUR_ACCOUNT/YOUR_REPOSITORY.git
git push -u production main
```

## 2. Connect the services

1. Create an empty Railway project. Add [PostgreSQL](https://docs.railway.com/databases/postgresql) and name the service `Postgres`. Wait for it to start.
2. Add a web service from your GitHub repository on `main`. The service root should contain `manage.py`, `requirements.txt` and `railway.toml`. Leave the root at its default for this repository.
3. On the web service, open **Settings → Networking → Generate Domain**. Copy the hostname without `https://` or a trailing slash. Railway exposes this as `RAILWAY_PUBLIC_DOMAIN`. If the initial build runs before configuration, complete step 3 below and redeploy.

## 3. Set web service variables

Generate a new secret on your Mac. Keep it private and stable across deployments.

```sh
python3 -c 'import secrets; print(secrets.token_urlsafe(64))'
```

In the **web service → Variables**, paste the following settings. Replace the secret placeholder with the generated value and the WhatsApp placeholder with your business number including country code, digits only. The database reference below assumes the database service is named `Postgres`. Use Railway's variable reference picker if the name differs.

```dotenv
SECRET_KEY=REPLACE_WITH_GENERATED_VALUE
DEBUG=False
STORE_PREVIEW=False
DATABASE_URL=${{Postgres.DATABASE_URL}}
TRUST_PROXY_HTTPS=True
STORE_WHATSAPP_NUMBER=REPLACE_WITH_COUNTRY_CODE_AND_NUMBER
STORE_CITY=Kanpur
```

You can also set `STORE_CONTACT_NUMBER`, `STORE_LOCATION`, `STORE_MAP_URL` and `STORE_INSTAGRAM_URL`. Check those values before sharing the store.

- Django automatically accepts the generated domain and Railway's health check host. If needed, set `ALLOWED_HOSTS` to the exact web hostname or a comma-separated list of additional hostnames. Omit protocols, paths and wildcards. Same-origin admin login needs no extra CSRF setting.
- Django automatically trusts the [HTTPS header supplied by Railway](https://docs.railway.com/networking/public-networking/specs-and-limits) when Railway provides its environment ID or public domain. Elsewhere, enable `TRUST_PROXY_HTTPS` only behind a trusted proxy that replaces the forwarded protocol header. Production requires PostgreSQL with TLS. The local `.env` can keep `DEBUG=True` and an empty `DATABASE_URL` for SQLite.
- Review and deploy the [Railway variable changes](https://docs.railway.com/variables). [railway.toml](../railway.toml) collects static assets for WhiteNoise, runs migrations, starts Gunicorn on Railway's port and checks `/healthz/`. A successful health check returns `ok` after querying the product table. If migration reports missing hosts, set `ALLOWED_HOSTS` explicitly to the generated hostname and redeploy.

### If the browser shows ERR_TOO_MANY_REDIRECTS

In the active Railway environment, open the Django web service's **Variables** tab. Set `TRUST_PROXY_HTTPS=True` and deploy the change. An explicit `False` overrides automatic detection. Leave HTTPS redirects and secure cookies enabled. Check the homepage with `curl -sS -D - -o /dev/null https://YOUR_HOSTNAME/`. Expect HTTP 200. If the browser remembers an old redirect, try a private window.

### If deployment says SECRET_KEY is missing

1. In the active Railway environment, open the Django web service's **Variables** tab. Set `SECRET_KEY` there. A key stored only in the database service or your Mac's `.env` is unavailable to the web service. Reuse your existing production key if you already have one.
2. Check the database reference and generated domain, then apply the pending changes and deploy. Migrations and Gunicorn require the live settings.
3. If the error is still from `collectstatic`, check that the deployed commit includes `ecomm/static_settings.py` and the build log includes `--settings=ecomm.static_settings`. Use the build command in `railway.toml` and remove any stale command override. This settings module is for static collection only. Leave `DJANGO_SETTINGS_MODULE` unset in Railway variables so the site and migrations use the regular settings.

### If the homepage returns 500

1. Keep `DEBUG=False`. Visit `/healthz/` on the same hostname. HTTP 200 with `ok` means Django could query the product table, including an empty one. A 503 from this Django view means that query raised a database error. A 200 on the admin sign-in page alone does not test the catalogue.
2. Open the web service's active deployment and select [Deploy Logs](https://docs.railway.com/observability/logs). Refresh the failing page once and search for `ERROR request_id=`. Match the ID in HTTP Logs. Production logs include the exception class, file locations and a database error code or category when available. The web responses stay generic.
3. Check that the Postgres service and its volume are online in the same environment as the web service. Check the web service's `DATABASE_URL` reference in the Railway variable picker. Avoid pasting credentials in a support chat.
4. To check the running app directly, use the Railway SSH instructions in section 4. Run the following **inside the web service**. Both commands are read-only.

```sh
python manage.py showmigrations products
python manage.py shell -c 'from products.models import Product; print(Product.objects.exists())'
```

Both `True` and `False` indicate a successful query. If either command fails, inspect the final exception privately. Never share an unredacted database URL or traceback.

| Diagnostic | What to check |
| --- | --- |
| `reason=dns`, `connection-refused` or `timeout` | Check Postgres status, logs, private connection reference and environment. |
| `reason=authentication` or `sqlstate=28P01` | Check the database credentials referenced by the web service. |
| `sqlstate=42P01` or `42703` | A table or column is missing. Confirm the database is the intended one. Check the pre-deploy migration logs and look for unchecked migrations. Back up the intended database before applying pending migrations. |
| `sqlstate=42501` | Check database role permissions. |
| `sqlstate=53300` or `reason=connection-limit` | Check database connection limits and active connections. |

If the deployment fails before the new code starts, check the pre-deploy logs for `python manage.py migrate --noinput`. Never reset the live database, delete its volume or fake migrations to clear an error.

## 4. Create the production admin

Install the [Railway CLI](https://docs.railway.com/cli) on your Mac. If you have Homebrew, run `brew install railway`. In the project folder run the commands below. Link to the correct project and production environment. Replace `YOUR_WEB_SERVICE` with the name of the Django service.

```sh
railway login
railway link
railway status
railway ssh --service YOUR_WEB_SERVICE --environment production
```

Inside the [remote shell](https://docs.railway.com/cli/ssh), run these commands. Pick a unique admin password when prompted.

```sh
python manage.py check --deploy
python manage.py createsuperuser
exit
```

Two [Django security warnings](https://docs.djangoproject.com/en/5.2/howto/deployment/checklist/) are expected. HSTS starts at one hour for this host. Subdomain enforcement (W005) and browser preload (W021) are off. Revisit these when you own the domain and can guarantee HTTPS on all affected hosts. Investigate any other warnings before opening the store.

## 5. Enable and verify backups

On your Mac, check the linked project, environment and database service name. With the current [Railway CLI](https://docs.railway.com/cli/postgres), run the setup once. Adjust the two names if they differ in your project.

```sh
railway status
sh scripts/railway_backups.sh Postgres production
```

The script sets daily, weekly and monthly PostgreSQL volume backups and lists the resulting schedules. Confirm all three under **Postgres → Backups**. You can also select these schedules there manually. Check that a completed snapshot appears. [Railway documents retention, storage charges and restores](https://docs.railway.com/volumes/backups). Take a manual backup before major changes. Test restoring into a separate service and verify the catalogue before switching the web service to a restored database.

### Optional independent database copy

Use a trusted Mac with the project dependencies installed and `pg_dump` and `pg_restore` matching the PostgreSQL server major version. The following zsh commands prompt privately for a reachable TLS-enabled PostgreSQL URL. For an external connection use Railway's public database URL if enabled. The internal URL is only reachable within Railway. The parentheses keep the URL out of subsequent commands.

```sh
(
  read -rs 'DATABASE_URL?PostgreSQL URL: '
  echo
  export DATABASE_URL
  .venv/bin/python scripts/backup_postgres.py
)
```

The script checks the archive listing and prints the file path under the ignored `backups/` directory. Store the dump in encrypted storage away from the web service. The file contains sensitive account data. To test a restore, create a new empty local database under a unique name and use the actual archive path.

```sh
createdb store_restore_test
pg_restore --exit-on-error --no-owner --no-privileges --dbname=store_restore_test backups/REPLACE_WITH_FILENAME.dump
psql -d store_restore_test -c 'SELECT COUNT(*) FROM products_product;'
```

Use a local PostgreSQL connection for the restore test. Never point those commands at the live store.

## 6. Check the store before sharing it

- Visit `/healthz/`, the homepage and `/admin/` over HTTPS. Sign in with the production admin you created.
- Add a category, product and price. Test search, product details and the WhatsApp draft on a phone. Verify the recipient and product details without sending a message.
- Use a stable hosted image URL or add [persistent storage](https://docs.railway.com/volumes) before depending on direct uploads. The production upload directory is `uploads/` next to `manage.py`. Back up any future image storage separately.
- For future updates, test locally, review and commit the changes, and push to the connected branch. Check the Railway deployment logs and the site after each release.
