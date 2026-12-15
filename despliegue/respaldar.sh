#!/usr/bin/env bash
set -euo pipefail
umask 077
cd "$(dirname "$0")/.."
dc=(docker compose --env-file .env.prod -f compose.prod.yaml)
mkdir -p "$HOME/respaldos"
dir=$(mktemp -d "$HOME/respaldos/libreria-$(date -u +%Y%m%dT%H%M%SZ)-XXXXXX")
"${dc[@]}" exec -T db sh -ec 'pg_dump -Fc -U "$POSTGRES_USER" "$POSTGRES_DB"' > "$dir/base.dump"
"${dc[@]}" exec -T db pg_restore -l < "$dir/base.dump" >/dev/null
"${dc[@]}" exec -T web tar czf - -C /app/media . > "$dir/media.tar.gz"
cd "$dir"
tar tzf media.tar.gz >/dev/null
if command -v sha256sum >/dev/null; then hash=(sha256sum); else hash=(shasum -a 256); fi
"${hash[@]}" base.dump media.tar.gz > SHA256SUMS
pwd
