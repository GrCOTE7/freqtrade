#!/usr/bin/env bash

# Bot 1 : Dryrun de Str1
# freqtrade trade -s Str001 -c user_data/bots/config1.json --db-url sqlite:///user_data/bots/trades1.dryrun.sqlite

# Bot 2 : bt1 de Str1
# freqtrade trade -s Str001 -c user_data/bots/config2.json --db-url sqlite:///user_data/bots/trades.bt1.sqlite

# Wrapper PROD (VPS) : cible les quatre bots définis dans docker-compose.prod.yml.
#
#   bash ft.sh up -d --force-recreate
#   bash ft.sh ps
#   bash ft.sh logs -f --tail=100
#   bash ft.sh run --rm --no-deps swing backtesting --timerange 20250101-20250601
#
# .env (secrets) est lu automatiquement par docker compose dans ce dossier.
set -euo pipefail

cd "$(dirname "$0")"
[[ -f .env ]] || { echo ".env manquant → bash gen_env.sh" >&2; exit 1; }

exec docker compose -p ft -f docker-compose.prod.yml "$@"
