# Despliegue y operación

## Destino

Para una entrega académica, la primera prueba propuesta es alwaysdata Free con PHP 8.4, MariaDB 11.8 si está disponible, HTTPS y tareas programadas. Valida la versión exacta, la colación, los límites del plan y las consultas externas desde el servidor. El plan está orientado a uso personal y tiene 1 GB de disco y 256 MB de RAM. Compila Vite fuera del alojamiento si la cuota de memoria es insuficiente.

- [alwaysdata Free](https://www.alwaysdata.com/en/offers/), [MariaDB](https://help.alwaysdata.com/en/docs/web-hosting/databases/mariadb/) y [tareas](https://help.alwaysdata.com/en/docs/web-hosting/tasks/).
- [OCI Always Free](https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm) permite MySQL 8.4 y cron propios, con capacidad regional e instancias recuperables por inactividad. Usa el Dockerfile si ya tienes acceso autorizado bajo las condiciones de la entrega.
- [Railway Free](https://docs.railway.com/pricing/free-plan) permite una demo con MySQL y tiene crédito mensual limitado, suspensión y cron fuera del plan gratuito.
- [Render Free](https://render.com/docs/free) permite PHP en Docker con HTTPS. Requiere un MySQL externo, el disco es efímero y el cron propio requiere otra modalidad. [Aiven anunció el retiro de MySQL Free](https://aiven.io/docs/products/mysql/howto/mysql-free-tier-migration-options).

## Preparar un artefacto desde Git

1. En un clon limpio, usa PHP 8.3 o posterior, Composer 2, Node 24 y npm 11. Las versiones de referencia son Node 24.22.3 y npm 11.19.1.
2. Ejecuta `sh deploy/build.sh`. El script instala desde los dos locks, comprueba los requisitos PHP y valida el manifiesto de Vite. Conserva `public/build` en el artefacto.
3. En el servidor, publica únicamente `public/` y concede escritura a `storage/` y `bootstrap/cache/` al proceso PHP. Mantén la configuración y los respaldos fuera del directorio público.
4. Crea `.env.production` a partir de `deploy/env.production.example` para Docker. En hosting directo usa el archivo `.env` privado o el gestor de variables del servidor. Configura `APP_ENV=production`, `APP_DEBUG=false`, `APP_URL` HTTPS y una `APP_KEY` generada una vez para ese entorno. Conserva la clave entre despliegues.
5. En hosting directo ajusta el host, motor y colación SQL. Si seleccionas MariaDB usa `DB_CONNECTION=mariadb` y una colación comprobada. Usa InnoDB, utf8mb4, permisos limitados y TLS si la base está en otro servidor. `MYSQL_ATTR_SSL_CA` apunta a la CA del proveedor. Comprueba tablas, restricciones, duplicados de correo y transacciones de inventario en una base desechable del mismo motor.
6. Configura `TRUSTED_PROXIES` solo si hay un proxy de confianza. Verifica `Secure`, `HttpOnly` y `SameSite=Lax` en la cookie web. CORS conserva el comportamiento de Laravel para clientes sin cookies cruzadas. La aplicación Android usará Bearer por HTTPS.
7. Tras tomar y probar un respaldo cuando exista una base previa, ejecuta `php artisan migrate:status --no-interaction` y `php artisan migrate --force --no-interaction` contra el destino confirmado. Aprovisiona el primer administrador con `php artisan usuarios:aprovisionar-administrador` en terminal privada. Entrega cuentas de empleado desde la API del administrador. Ejecuta `php artisan optimize --no-interaction` después de inyectar las variables. Evita generar claves o disparar migraciones mediante `composer setup` en cada release.

## Docker y HTTPS

Con dominio DNS apuntado a la VM, puertos 80/443 disponibles y secretos configurados, usa estos pasos en el entorno autorizado:

```sh
docker compose --env-file .env.production -f deploy/compose.yaml build web
docker compose --env-file .env.production -f deploy/compose.yaml up -d db
docker compose --env-file .env.production -f deploy/compose.yaml run --rm web php artisan migrate --force --no-interaction
docker compose --env-file .env.production -f deploy/compose.yaml run --rm web php artisan usuarios:aprovisionar-administrador
docker compose --env-file .env.production -f deploy/compose.yaml up -d web scheduler gateway
```

El gateway obtiene TLS para `PUBLIC_HOST`. MySQL está en una red privada y usa volumen persistente. En hosting directo configura una tarea por minuto equivalente a `cd /ruta/privada && php artisan schedule:run --no-interaction`. Confirma con `schedule:list` y registra la ejecución de la purga a medianoche UTC. Docker ejecuta el scheduler como proceso dedicado.

## Respaldo, restauración y reversión

- En Docker, `sh deploy/backup.sh /ruta/privada/tienda.sql` produce un dump consistente con permisos privados y rechaza sobrescribir un destino existente. En hosting administrado exporta mediante su mecanismo de respaldo o `mysqldump --single-transaction`. Conserva el respaldo fuera del servidor si la política lo requiere.
- Para ensayar restauración, crea una instancia o esquema aislado con credencial propia y sin acceso de escritura al original. Configura un archivo privado de opciones para ese destino y comprueba con `SELECT DATABASE()` la conexión antes de importar. Ejecuta `mysql --defaults-extra-file=/ruta/privada/restauracion.cnf --database=tienda_mascotas_restore < /ruta/privada/tienda.sql`. Con la aplicación conectada a la copia, verifica `migrate:status`, conteos, claves foráneas y una lectura. Retira la copia solo si se autorizó su eliminación.
- Para volver a una versión anterior, conserva la revisión o imagen previa y las variables persistentes. Despliega el artefacto anterior si el esquema sigue siendo compatible. Si necesitas recuperar la base, verifica primero el respaldo en el destino aislado y acuerda una ventana con el responsable de los datos.

## Comprobaciones posteriores

- Ejecuta la colección `bruno-humo` con cada rol. Debe confirmar HTTPS, `/up`, `/ready`, perfil, catálogo, resumen, recursos externos y revocación.
- Abre Breeze en navegador y confirma que ambas rutas de Scramble rechazan invitado y empleado, y admiten al administrador autenticado por web.
- Comprueba el scheduler y las integraciones según [INTEGRACIONES.md](INTEGRACIONES.md). El plan y el Dockerfile requieren una primera validación en el host real.
