#!/bin/sh
set -eu

PROJECT_ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
TAILWIND_BIN=${TAILWIND_BIN:-tailwindcss}

cd "$PROJECT_ROOT"
if [ "${1:-}" = "--watch" ]; then
    exec "$TAILWIND_BIN" -i assets/css/site.css -o static/css/site.css --watch
fi

exec "$TAILWIND_BIN" -i assets/css/site.css -o static/css/site.css --minify
