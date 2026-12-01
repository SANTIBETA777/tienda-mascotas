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

## Alwaysdata Free

La versión `7396a30` se instaló por SSH en `/home/tienda-mascotas-santibeta/tienda-mascotas/releases/7396a30`. OpenSSH fijó la clave ED25519 tras contrastar su huella con el panel oficial. El alojamiento ejecuta PHP 8.4.28, Composer 2.11.3 y MariaDB 11.8.9. La versión instalada ocupa 128 MB según `du -sh`.

El archivo `.env` se comparte fuera de la raíz pública, con permisos `0600`. La contraseña de MariaDB se introdujo en una ventana local de entrada oculta y viajó por SSH. Se verificaron el certificado y el nombre del servidor MariaDB con la CA del sistema. Laravel confirmó un cifrado TLS activo antes de aplicar las nueve migraciones a la base vacía. `APP_ENV=production` y `APP_DEBUG=false` se comprobaron sin imprimir la clave de la aplicación. Después de `php artisan optimize --no-interaction`, reaplica `chmod 600 bootstrap/cache/config.php` porque la caché incluye credenciales.

En **Web → Sites** configura el sitio PHP para `tienda-mascotas-santibeta.alwaysdata.net` con raíz `/home/tienda-mascotas-santibeta/tienda-mascotas/current/public` y activa la redirección de HTTP a HTTPS. En **Advanced → Scheduled Tasks**, programa cada minuto este comando como el usuario principal de la cuenta.

```sh
cd /home/tienda-mascotas-santibeta/tienda-mascotas/current && php artisan schedule:run --no-interaction
```

Se verificó la redirección HTTP a HTTPS y el acceso a la raíz pública. El scheduler de Laravel programa la purga de Sanctum a las 00:00 UTC. Los registros de la tarea 40558 de Alwaysdata confirmaron la recurrencia cada minuto también después de activar Sentry. [Resultados del release activo](RESULTADOS_PRUEBAS.md#sentry-en-producción)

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

### Exportación de MariaDB a B2

El comando de respaldos queda deshabilitado mediante `B2_BACKUP_ENABLED=false`. Antes de habilitarlo, verifica la cuenta y el bucket privados, la cuota disponible, el acceso de exportación a MariaDB y la prueba sintética completa. No hay una tarea programada de B2.

El respaldo contiene datos de aplicación, incluidos los hashes de contraseñas de los usuarios que necesita una recuperación completa. Por eso se cifra en el servidor antes de subirlo y se descifra solo en el equipo de recuperación. La exportación no incorpora contraseñas operativas, archivos de entorno, llaves privadas ni registros.

1. Crea un usuario de MariaDB exclusivo para respaldos con acceso `SELECT` al esquema autorizado y `REQUIRE SSL`. Añade `SHOW VIEW` si hay vistas que respaldar. Configura `B2_DB_HOST`, `B2_DB_PORT`, `B2_DB_DATABASE`, `B2_DB_USERNAME`, `B2_DB_PASSWORD` y `B2_DB_SSL_CA` con la CA confiable del servidor. El cliente requiere coincidencia del certificado con el host.
2. En el equipo de recuperación, genera una identidad nativa de `age` y guárdala en almacenamiento privado con copia de recuperación bajo custodia. Configura en Alwaysdata únicamente el destinatario público `age1…` como `B2_BACKUP_RECIPIENT`. El comando usa `bash`, `timeout`, `gzip`, `head`, `mariadb-dump` y `age`. `B2_BACKUP_BASH`, `B2_BACKUP_DUMP` y `B2_BACKUP_AGE` permiten indicar rutas de binarios.
3. Con autorización para copiar los datos de producción, habilita B2 en CLI, regenera la caché privada y ejecuta `php artisan respaldos:base-datos --database=BASE_AUTORIZADA --no-interaction`. Guarda por separado el nombre de objeto, la versión y el SHA-256 de la salida. El comando hace una exportación transaccional, conserva la estructura de las tablas operativas sin sus filas y transmite el archivo solo después del cifrado. El límite es 50 MiB cifrados por copia. Las opciones temporales de MariaDB se retiran al cerrar la exportación y el archivo cifrado se retira en éxito o fallo.
4. Comprueba la clave y la versión en el panel y verifica que su cifrado sea SSE-B2. Mantén la programación deshabilitada hasta completar el primer ensayo de recuperación autorizado. Si el equipo sufrió una interrupción abrupta, revisa los directorios `storage/framework/b2-<uuid>` una vez descartada una ejecución activa. El archivo de bloqueo debe permanecer en el almacenamiento compartido.

### Recuperación aislada

1. Comprueba que el destino sea una instancia desechable o un esquema nuevo vacío con usuario exclusivo y sin acceso a la base de producción. Verifica con `SELECT DATABASE()` el destino conectado por TLS. Usa el cliente MariaDB de la versión de destino.
2. Descarga la **versión exacta** del objeto en una carpeta privada del equipo de recuperación mediante una credencial temporal de solo lectura. Comprueba la huella contra el registro separado de la subida con `php artisan respaldos:verificar-integridad <archivo-cifrado> --sha256=HUELLA_REGISTRADA --no-interaction`. En un equipo sin Laravel, usa `sha256sum` o `Get-FileHash -Algorithm SHA256 -LiteralPath <archivo>` y compara con el registro.
3. Usa `age --decrypt -i <identidad-privada> -o respaldo.sql.gz <archivo-cifrado>` y comprueba el gzip con `gzip -t respaldo.sql.gz`. Con Bash y `set -o pipefail`, importa desde `gzip -dc respaldo.sql.gz` a `mariadb --defaults-file=<opciones-privadas-del-destino> <esquema-aislado>`. El archivo de opciones del destino debe requerir TLS verificado. Conserva ambos artefactos dentro de la carpeta privada durante el ensayo.
4. Verifica estructura, conteos y relaciones de catálogo e inventario. Confirma que las tablas de sesiones, caché, restablecimiento de contraseña, colas y tokens están vacías. Retira los temporales y revoca la clave de lectura del ensayo. Documenta versión, hash y resultado sin datos de usuarios.

Para revertir el release, deshabilita el respaldo, restaura el enlace `current` al release anterior y coordina el reinicio de FastCGI. Verifica la salud, la API y el scheduler. Los respaldos confirmados se conservan según el ciclo de vida del bucket.

### Procedimiento anterior con Docker

- En Docker, `sh deploy/backup.sh /ruta/privada/tienda.sql` produce un dump consistente con permisos privados y rechaza sobrescribir un destino existente. En hosting administrado exporta mediante su mecanismo de respaldo o `mysqldump --single-transaction`. Conserva el respaldo fuera del servidor si la política lo requiere.
- Para ensayar restauración, crea una instancia o esquema aislado con credencial propia y sin acceso de escritura al original. Configura un archivo privado de opciones para ese destino y comprueba con `SELECT DATABASE()` la conexión antes de importar. Ejecuta `mysql --defaults-extra-file=/ruta/privada/restauracion.cnf --database=tienda_mascotas_restore < /ruta/privada/tienda.sql`. Con la aplicación conectada a la copia, verifica `migrate:status`, conteos, claves foráneas y una lectura. Retira la copia solo si se autorizó su eliminación.
- Para volver a una versión anterior, conserva la revisión o imagen previa y las variables persistentes. Despliega el artefacto anterior si el esquema sigue siendo compatible. Si necesitas recuperar la base, verifica primero el respaldo en el destino aislado y acuerda una ventana con el responsable de los datos.

## Comprobaciones posteriores

- Ejecuta la colección `bruno-humo` con cada rol. Debe confirmar HTTPS, `/up`, `/ready`, perfil, catálogo, resumen, recursos externos y revocación.
- Abre Breeze en navegador y confirma que ambas rutas de Scramble rechazan invitado y empleado, y admiten al administrador autenticado por web.
- Comprueba el scheduler y las integraciones según [INTEGRACIONES.md](INTEGRACIONES.md). El plan y el Dockerfile requieren una primera validación en el host real.
