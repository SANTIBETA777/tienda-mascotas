#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
composer install --no-dev --no-interaction --prefer-dist --optimize-autoloader
composer check-platform-reqs --no-dev --no-interaction
npm ci
npm run build
test -s public/build/manifest.json
