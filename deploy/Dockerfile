FROM node:24-bookworm-slim AS assets
WORKDIR /app
COPY package.json package-lock.json .npmrc vite.config.js ./
COPY resources resources
RUN npm ci && npm run build && test -s public/build/manifest.json

FROM php:8.4-apache-bookworm
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates libonig-dev libxml2-dev unzip \
    && docker-php-ext-install pdo_mysql opcache \
    && (php -m | grep -qi '^mbstring$' || docker-php-ext-install mbstring) \
    && (php -m | grep -qi '^dom$' || docker-php-ext-install dom xml) \
    && a2enmod rewrite \
    && rm -rf /var/lib/apt/lists/*
COPY --from=composer:2 /usr/bin/composer /usr/bin/composer
COPY deploy/apache.conf /etc/apache2/sites-available/000-default.conf
WORKDIR /var/www/html
COPY . .
COPY --from=assets /app/public/build /var/www/html/public/build
RUN mkdir -p storage/framework/cache/data storage/framework/sessions storage/framework/views storage/logs bootstrap/cache \
    && composer install --no-dev --no-interaction --prefer-dist --optimize-autoloader \
    && composer check-platform-reqs --no-dev --no-interaction \
    && chown -R www-data:www-data storage bootstrap/cache
