#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
umask 077
target="${1:?Indica un destino privado para el respaldo}"
case "$target" in
  /*) ;;
  *) echo "Usa una ruta absoluta fuera del directorio p?blico." >&2; exit 1 ;;
esac
test ! -e "$target"
temporary=$(mktemp "$target.XXXXXXXX")
trap 'rm -f "$temporary"' EXIT HUP INT TERM
docker compose --env-file .env.production -f deploy/compose.yaml exec -T db sh -eu -c '
    export MYSQL_PWD="$MYSQL_PASSWORD"
    exec mysqldump --single-transaction --no-tablespaces --set-gtid-purged=OFF -u "$MYSQL_USER" "$MYSQL_DATABASE"
' > "$temporary"
test -s "$temporary"
ln "$temporary" "$target"
