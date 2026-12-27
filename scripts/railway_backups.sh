#!/bin/sh
# Run once from a linked Railway project. No credentials are stored in this repo.
set -eu
if [ "$#" -ne 2 ]; then
    echo "Usage: sh scripts/railway_backups.sh POSTGRES_SERVICE ENVIRONMENT" >&2
    exit 2
fi
railway postgres pitr schedule set --service "$1" --environment "$2" --daily --weekly --monthly
railway postgres pitr schedule list --service "$1" --environment "$2"
