# Tienda de Mascotas

Tienda de Mascotas es un sistema académico de catálogo e inventario desarrollado para los instrumentos **Conocimiento**, **Desempeño** y **Producto** de Fundamentos de Aplicaciones Móviles. Integra una aplicación web Laravel Breeze, una API REST versionada y una aplicación Flet que trabaja con los datos de producción.

## Acceso rápido al proyecto

| Recurso | Enlace |
|---|---|
| Aplicación web en producción | [Tienda de Mascotas](https://tienda-mascotas-santibeta.alwaysdata.net/) |
| Repositorio GitHub | [SANTIBETA777/tienda-mascotas](https://github.com/SANTIBETA777/tienda-mascotas) |
| Código del backend Laravel | [Modelos, servicios y controladores](app/) · [Rutas](routes/) |
| Código de la aplicación Flet | [Aplicación móvil](mobile/) |
| Colección Bruno | [Peticiones v1 y v2](bruno/) |
| Documentación técnica | [Documentación del proyecto](docs/) · [Ficha de Producto](docs/ENTREGA_PRODUCTO.md) |
| API REST v1 | [URL base v1](https://tienda-mascotas-santibeta.alwaysdata.net/api/v1) · [Scramble v1](https://tienda-mascotas-santibeta.alwaysdata.net/docs/api) · [OpenAPI JSON](https://tienda-mascotas-santibeta.alwaysdata.net/docs/api.json) |
| API REST v2 | [URL base v2](https://tienda-mascotas-santibeta.alwaysdata.net/api/v2) · [Scramble v2](https://tienda-mascotas-santibeta.alwaysdata.net/docs/api/v2) · [OpenAPI JSON](https://tienda-mascotas-santibeta.alwaysdata.net/docs/api/v2.json) |
| GitHub Release 1.0.0 | [Versión publicada](https://github.com/SANTIBETA777/tienda-mascotas/releases/tag/v1.0.0) |
| Descarga directa del APK | [tienda-mascotas.apk](https://github.com/SANTIBETA777/tienda-mascotas/releases/download/v1.0.0/tienda-mascotas.apk) |
| PowerPoint de Producto | [Ver archivo en GitHub](https://github.com/SANTIBETA777/tienda-mascotas/blob/main/docs/Presentacion_Producto_Final.pptx) |
| Descarga del PowerPoint de Producto | [Presentacion_Producto_Final.pptx](https://github.com/SANTIBETA777/tienda-mascotas/raw/main/docs/Presentacion_Producto_Final.pptx) |
| Video final de Producto | [Ver en Vidyard](https://share.vidyard.com/watch/fSh36woivzsrb28xAS7DAn) |

`/api/v1` y `/api/v2` son URL base. Usa una [ruta concreta](#api) y un token Bearer para los endpoints protegidos. Scramble y OpenAPI JSON requieren una sesión web con rol de administrador. Los accesos de evaluación se entregan por un canal privado.

## Entregables académicos

### Instrumento 1 — Conocimiento

[Presentación](https://github.com/SANTIBETA777/tienda-mascotas/blob/main/docs/Tienda_Mascotas_Presentacion_Final.pptx) · [Video en Vidyard](https://share.vidyard.com/watch/ybs5cAscMpEGZ7MCZbjYkA) · [Ficha de entrega](docs/ENTREGA_CONOCIMIENTO.md) · [Matriz de control](docs/CONTROL_CONOCIMIENTO.md) · [Pruebas de clientes](docs/PRUEBAS_CLIENTES.md)

### Instrumento 2 — Desempeño

[Presentación](https://github.com/SANTIBETA777/tienda-mascotas/blob/main/mobile/docs/Presentacion_Desempeno.pptx) · [Video en Vidyard](https://share.vidyard.com/watch/5mRv4wFYxeUuhqXva3iPif) · [Ficha de entrega](mobile/docs/ENTREGA_DESEMPENO.md) · [Matriz de Desempeño](mobile/docs/MATRIZ_DESEMPENO.md) · [Documentación de Flet](mobile/README.md)

### Instrumento 3 — Producto

- [Video final](https://share.vidyard.com/watch/fSh36woivzsrb28xAS7DAn) · [PowerPoint en GitHub](https://github.com/SANTIBETA777/tienda-mascotas/blob/main/docs/Presentacion_Producto_Final.pptx) · [Descargar PowerPoint](https://github.com/SANTIBETA777/tienda-mascotas/raw/main/docs/Presentacion_Producto_Final.pptx)
- [Repositorio](https://github.com/SANTIBETA777/tienda-mascotas) · [Backend](app/) · [Código Flet](mobile/) · [Web](https://tienda-mascotas-santibeta.alwaysdata.net/)
- [APK 1.0.0](https://github.com/SANTIBETA777/tienda-mascotas/releases/download/v1.0.0/tienda-mascotas.apk) · [GitHub Release](https://github.com/SANTIBETA777/tienda-mascotas/releases/tag/v1.0.0) · [Scramble v1](https://tienda-mascotas-santibeta.alwaysdata.net/docs/api) · [Scramble v2](https://tienda-mascotas-santibeta.alwaysdata.net/docs/api/v2) · [Bruno](bruno/)
- [Matriz de cumplimiento](docs/MATRIZ_PRODUCTO.md) · [Ficha de entrega técnica](docs/ENTREGA_PRODUCTO.md)

Esta presentación es un material complementario elaborado voluntariamente por el estudiante. Aunque el instrumento de evaluación Producto no exige una presentación en PowerPoint, se incluye para facilitar la comprensión de la arquitectura, las funcionalidades y el funcionamiento de la aplicación desarrollada.

## Instalar Tienda de Mascotas en Android

1. Abre el [enlace de descarga del APK](https://github.com/SANTIBETA777/tienda-mascotas/releases/download/v1.0.0/tienda-mascotas.apk) en un dispositivo Android compatible y descarga el archivo.
2. Abre el APK y, si Android lo solicita, autoriza a la aplicación que abrió el archivo a instalar desde fuentes desconocidas.
3. Pulsa **Instalar** y luego **Abrir**.
4. Con conexión a internet, inicia sesión con las credenciales de evaluación entregadas por privado.

El APK se conecta por HTTPS a la API de producción y comparte la información del servidor con la web. Tras la sincronización, los datos guardados en SQLite pueden consultarse sin conexión. El estudiante confirmó la instalación en dos dispositivos Android.

El profesor puede instalar el APK desde el propio teléfono. Laravel, Python, Flet, Bruno, ADB, scrcpy y el computador del estudiante se usan para desarrollo o demostración. El APK es compatible únicamente con Android.

## Problema y objetivo

La tienda necesita conocer las existencias reales, evitar que una salida deje un saldo negativo y saber quién realizó cada movimiento. El objetivo es gestionar productos, categorías e inventario desde la web y Flet, con datos compartidos, permisos por rol e indicadores para la operación.

## Funcionalidades

- **Catálogo.** Categorías administrables con tipo de mascota y productos asociados. Filtros por categoría, tipo, marca y disponibilidad.
- **Inventario.** Entradas, salidas y ajustes de existencias. Laravel registra responsable, fecha y motivo, calcula el saldo y rechaza salidas que dejarían stock negativo.
- **Historial.** Consulta paginada con filtros por producto, operación y fecha. Flet ofrece un selector de fecha y ordenación de columnas. El administrador puede editar o retirar movimientos según las reglas de inventario.
- **Dashboard.** Totales de catálogo y existencias, valor del inventario, movimientos recientes, barras de actividad, línea de balance y gráfico de productos por categoría.
- **Flet.** Inicio y restauración de sesión, navegación por rol, temas claro y oscuro, validación de formularios y estados de carga, error y reintento.
- **Interfaz web.** Sesión Breeze y diseño basado en Flet, con catálogo, inventario, historial, temas claro y oscuro y reportes filtrados. El puente web utiliza la sesión, CSRF y las políticas de Laravel.
- **Recursos de mascotas.** Razas de Dog CEO y metadatos e imágenes de CATAAS servidos por Laravel.

## Tecnologías y arquitectura

El entorno local se comprobó con PHP 8.3, Laravel 13, MySQL 9.1 en WampServer, Composer, Blade, Breeze y recursos compilados con Vite 8 y Tailwind CSS 4. La aplicación móvil usa Python 3.13.5, Flet 1.1.4, Flet Charts y Flet Secure Storage. Sanctum 4 gestiona los tokens, Scramble 0.13 genera OpenAPI y Alwaysdata aloja la web y la API sobre HTTPS con MariaDB.

```mermaid
flowchart LR
    Web["Chrome / Breeze"] -->|"Sesión web"| Laravel["Laravel"]
    Flet["Flet Android, Windows y Chrome"] -->|"HTTPS, JSON y Bearer"| API["API REST v1 / Sanctum"]
    API --> Laravel
    Laravel -->|"Eloquent y transacciones"| DB[("MySQL / MariaDB")]
    Laravel -->|"HTTP, reintentos y caché"| Ext["Dog CEO y CATAAS"]
```

Breeze y Flet comparten usuarios y datos. Laravel aplica las políticas de acceso, valida solicitudes con Form Requests y serializa respuestas con API Resources. Flet consulta y modifica datos por la API. Su MVC adaptado separa pantallas, modelos, servicios HTTP, validadores y coordinación de sesión. [Arquitectura móvil](docs/PLAN_FLET.md)

La sincronización bidireccional se comprobó entre Breeze y Chrome del Moto G9 Plus por USB. Una categoría creada desde Flet apareció en el selector de Breeze y un producto creado en Breeze apareció en Flet con el mismo ID. La [matriz de Desempeño](mobile/docs/MATRIZ_DESEMPENO.md) identifica los registros temporales usados y las evidencias.

| Carpeta | Contenido |
|---|---|
| `app/` | Modelos, servicios de inventario, políticas, controladores web y API v1/v2, validación y recursos. |
| `routes/`, `resources/views/` | Rutas de Laravel y vistas Breeze con Blade. |
| `database/`, `tests/` | Migraciones, fábricas, datos locales de prueba y suite PHPUnit. |
| `mobile/` | Aplicación Flet, servicios, pantallas, pruebas y documentación de Desempeño. |
| `bruno/`, `bruno-humo/`, `insomnia/` | Colecciones para probar el contrato y verificar la API. |
| `docs/`, `deploy/` | Entrega de Conocimiento, evidencias, OpenAPI y preparación de despliegue. |

## Configuración y ejecución local

### Laravel

Requiere PHP 8.3 o compatible con `composer.json`, Composer, MySQL con `pdo_mysql` e InnoDB, Node.js y npm para compilar Vite. El entorno documentado usa la colación `utf8mb4_0900_ai_ci` en MySQL local. Crea una base local `tienda_mascotas_api` y configura sus credenciales en el archivo de entorno privado.

```powershell
composer install
if (!(Test-Path .env)) { Copy-Item .env.example .env }
```

Completa `DB_HOST`, `DB_PORT`, `DB_DATABASE`, `DB_USERNAME` y `DB_PASSWORD`. Si `APP_KEY` está vacía, ejecuta `php artisan key:generate --no-interaction`. Verifica que Artisan muestre la base local prevista antes de migrar.

```powershell
php artisan config:show database.connections.mysql.database --no-interaction
php artisan migrate --no-interaction
npm ci
npm run build
php artisan serve --no-interaction
```

La URL habitual es `http://127.0.0.1:8000`. En WampServer, configura la raíz del sitio en `public/`. Para preparar las cuentas locales de demostración, el comando interactivo `php artisan db:seed --class=DemoUsersSeeder` pide las contraseñas mediante entrada oculta y se ejecuta una vez sobre el entorno local preparado.

| Configuración | Variables |
|---|---|
| Aplicación | `APP_ENV`, `APP_URL`, `APP_KEY`, `APP_DEBUG` |
| Base de datos | `DB_CONNECTION`, `DB_HOST`, `DB_PORT`, `DB_DATABASE`, `DB_USERNAME`, `DB_PASSWORD`, `DB_CHARSET`, `DB_COLLATION` |
| Sesión y caché | `SESSION_DRIVER`, `SESSION_SECURE_COOKIE`, `CACHE_STORE` |
| Sentry y Better Stack | `SENTRY_LARAVEL_DSN`, `SENTRY_RELEASE`, `BETTER_STACK_LOGS_URL`, `BETTER_STACK_SOURCE_TOKEN` |
| Backblaze B2 | `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_DEFAULT_REGION`, `AWS_BUCKET`, `AWS_ENDPOINT` |
| Resend | `MAIL_MAILER`, `RESEND_API_KEY`, `RESEND_FROM_ADDRESS` |

Usa las plantillas [local](.env.example) y [de despliegue](deploy/env.production.example) según el entorno.

### Flet

Desde `mobile/`, prepara el entorno con Python 3.13.5 y el extra de escritorio. `config.py` centraliza `API_BASE_URL` y apunta de forma predeterminada a la API de producción.

```powershell
python -m venv .venv
& .\.venv\Scripts\python.exe -m pip install -r requirements.txt
& .\.venv\Scripts\python.exe -m pip install "flet[desktop]==1.1.4"
& .\.venv\Scripts\python.exe -B main.py
```

La [guía móvil](mobile/README.md) describe cómo mantener el escritorio y Chrome del Motorola abiertos en procesos Python independientes, con ADB reverse para USB.

### Android y funcionamiento sin conexión

Para construir el APK con el JDK y el SDK de Android configurados, ejecuta `flet build apk` desde `mobile/` con el entorno virtual activo. Flet deja el instalable en `mobile/build/apk/`. Con la depuración USB habilitada, instala el archivo con `adb install -r <ruta-al-apk>` y abre **Tienda de Mascotas** en el teléfono.

Con conexión, inicia sesión y visita las pantallas que vas a consultar sin red. La aplicación conserva en SQLite las lecturas ya realizadas de esa cuenta. En modo avión se muestran los datos guardados y la hora de la última sincronización. Las operaciones que modifican datos requieren conexión. Al recuperar la red, la aplicación revalida las lecturas anteriores. Cuando el servidor rechaza un token vencido, vuelve al formulario de inicio de sesión.

El APK se probó en un Moto G9 Plus con Android 11. La prueba bidireccional creó un producto temporal en la web y leyó el mismo ID en Android. El cambio de marca desde el APK apareció en la web antes de retirar el registro temporal.

Desde **Historial**, selecciona el producto, tipo de movimiento o rango de fechas y usa **Exportar Excel** o **Exportar PDF**. Ambos formatos reúnen los movimientos filtrados e indicadores. La [guía móvil](mobile/README.md) detalla el almacenamiento local, la recuperación de pantalla y la exportación. Los resultados de Producto se registran en la [matriz de cumplimiento](docs/MATRIZ_PRODUCTO.md).

## API

La URL base local es `http://127.0.0.1:8000/api/v1`. En producción usa `https://tienda-mascotas-santibeta.alwaysdata.net/api/v1`. Define `base_url` como el origen de Laravel, sin `/api/v1`, cuando uses la colección Bruno o las variables de esta guía.

Envía `Accept: application/json` y, si hay cuerpo JSON, `Content-Type: application/json`. Inicia sesión en `POST /api/v1/login` con `email`, `password` y `device_name`. El campo `device_name` es obligatorio y se usa como nombre del token.

```json
{
  "email": "<correo de la cuenta de prueba>",
  "password": "<contraseña elegida localmente>",
  "device_name": "Insomnia de demostración"
}
```

Conserva `access_token` en una variable privada y envíalo en `Authorization: Bearer <token>`. El token dura 24 horas. `POST /api/v1/logout` revoca únicamente el token usado para esa solicitud.

El **empleado** consulta el catálogo y el historial, registra entradas y salidas y actualiza existencias. El **administrador** también gestiona categorías y productos, edita o retira movimientos y puede registrar cuentas de empleado mediante la API.

### Endpoints y roles

Las rutas de la tabla son relativas a `/api/v1`. **Ambos** significa que pueden acceder un `administrador` y un `empleado` autenticados.

| Método | Ruta | Permiso | Resultado esperado |
|---|---|---|---|
| `POST` | `/login` | Público | `200` con usuario y token |
| `POST` | `/register` | Administrador | `201` con la nueva cuenta de empleado |
| `GET` | `/me` | Ambos | `200` con perfil y rol |
| `GET` | `/user` | Ambos | `200`, alias de `/me` |
| `POST` | `/logout` | Ambos | `204`, revoca el token actual |
| `GET` | `/categorias` | Ambos | `200`, lista paginada |
| `POST` | `/categorias` | Administrador | `201`, crea una categoría |
| `GET` | `/categorias/{categoria}` | Ambos | `200`, consulta una categoría |
| `PUT` | `/categorias/{categoria}` | Administrador | `200`, reemplaza los campos de la categoría |
| `PATCH` | `/categorias/{categoria}` | Administrador | `200`, cambia solo los campos enviados |
| `DELETE` | `/categorias/{categoria}` | Administrador | `204`, elimina una categoría sin productos |
| `GET` | `/productos` | Ambos | `200`, lista paginada y filtrable |
| `POST` | `/productos` | Administrador | `201`, crea un producto |
| `GET` | `/productos/{producto}` | Ambos | `200`, consulta un producto |
| `PUT` | `/productos/{producto}` | Administrador | `200`, reemplaza los campos del producto |
| `PATCH` | `/productos/{producto}` | Administrador | `200`, cambia solo los campos enviados |
| `DELETE` | `/productos/{producto}` | Administrador | `204`, elimina un producto y conserva su historial de movimientos |
| `PATCH` | `/productos/{producto}/stock` | Ambos | `200`, fija una cantidad absoluta y registra la diferencia |
| `GET` | `/movimientos-inventario` | Ambos | `200`, lista paginada y filtrable |
| `POST` | `/movimientos-inventario` | Ambos | `201`, registra una entrada o salida |
| `GET` | `/movimientos-inventario/{movimiento}` | Ambos | `200`, consulta un movimiento |
| `PUT` | `/movimientos-inventario/{movimiento}` | Administrador | `200`, reemplaza un movimiento y ajusta el stock |
| `PATCH` | `/movimientos-inventario/{movimiento}` | Administrador | `200`, edita parte del movimiento y ajusta el stock |
| `DELETE` | `/movimientos-inventario/{movimiento}` | Administrador | `204`, elimina un movimiento y revierte su efecto cuando corresponde |
| `GET` | `/resumen` | Ambos | `200`, devuelve los indicadores |
| `GET` | `/recursos-mascotas` | Ambos | `200` con uno o ambos proveedores disponibles |

- **Paginación.** Los listados aceptan `page` y `per_page`. El tamaño por defecto es 15 y el máximo actual es 100. La respuesta incluye `data`, `links` y `meta`.
- **Filtros.** Productos acepta `categoria_id`, `tipo_mascota`, `marca` y `disponible`. Para `disponible`, `true` o `1` indica stock positivo y `false` o `0` indica stock cero. Los movimientos aceptan `producto_id`, `tipo` (`entrada` o `salida`) y `desde` y `hasta` inclusivos en formato `AAAA-MM-DD`.
- **Actualizaciones.** `PUT` exige los campos obligatorios completos. `PATCH` conserva los campos omitidos. La ruta de stock acepta únicamente `{"stock": 12}` como cuerpo de ejemplo. El valor es absoluto, admite cero y repetirlo no duplica el movimiento.
- **Inventario.** El movimiento requiere `producto_id`, `tipo`, `cantidad` y `motivo`. El responsable proviene del token. El stock no puede quedar fuera de rango. Los precios y el valor total del inventario se devuelven como cadenas de dos decimales.
- **Errores.** `401` indica falta de autenticación válida, `403` falta de permiso, `404` registro inexistente, `422` datos o credenciales incorrectos y `429` exceso de solicitudes. `409` cubre conflictos como borrar una categoría con productos o editar el movimiento de un producto eliminado. `503` en recursos externos indica que fallaron ambos proveedores.
- **Límites.** El inicio de sesión admite cinco solicitudes por minuto por IP. Categorías, productos, inventario y resumen comparten 60 solicitudes por minuto por usuario autenticado. `429` incluye `Retry-After`.

### Versionamiento del catálogo

`GET /api/v2/productos` usa el token Sanctum emitido por `POST /api/v1/login` para administrador y empleado. Acepta `categoria_id`, `tipo_mascota`, `marca`, `disponible`, `page` y `per_page`. Comparte la cuota de 60 solicitudes por minuto por usuario con las operaciones de catálogo e inventario v1. Flet sigue usando `/api/v1`.

| Contrato | v1 | v2 |
| --- | --- | --- |
| Registros | `data` con el producto y su categoría | `data` con los mismos campos y tipos |
| Página y tamaño | `meta.current_page`, `meta.per_page` | `paginacion.pagina`, `paginacion.por_pagina` |
| Última página y total | `meta.last_page`, `meta.total` | `paginacion.ultima_pagina`, `paginacion.total` |
| Anterior y siguiente | `links.prev`, `links.next` | `paginacion.anterior`, `paginacion.siguiente`, con URL v2 y los filtros |
| Otros datos | Enlaces primero y último y metadatos adicionales de Laravel | Paginación con los seis campos de esta tabla |

Scramble mantiene `/docs/api` y `/docs/api.json` para v1. La v2 está desplegada en `/docs/api/v2` y `/docs/api/v2.json`. En producción, las dos especificaciones requieren una sesión web de administrador. La colección [Bruno](bruno/) incluye **API v1** y **API v2**. [Interfaz v2](https://tienda-mascotas-santibeta.alwaysdata.net/docs/api/v2) · [OpenAPI JSON v2](https://tienda-mascotas-santibeta.alwaysdata.net/docs/api/v2.json)

Abre `bruno/` como colección. `v1/` agrupa las peticiones del contrato original. `v2/` incluye el catálogo, los filtros, la comparación de contratos y las comprobaciones de acceso. Define `base_url` con el origen HTTPS y usa un entorno privado para las credenciales y tokens de ambos roles. Las pruebas de escritura deben ejecutarse en el entorno aislado `Pruebas`.

### APIs públicas

| Proveedor | Petición de éxito | Caso de error |
|---|---|---|
| [Dog CEO](https://dog.ceo/dog-api/documentation/) | `GET https://dog.ceo/api/breeds/list/all` devuelve razas y subrazas en JSON | `GET https://dog.ceo/api/breed/raza-inexistente-987654/images/random` devuelve `404` |
| [CATAAS](https://cataas.com/doc.html) | `GET https://cataas.com/cat?json=true` devuelve metadatos y la URL de una imagen | `GET https://cataas.com/cat/etiqueta-inexistente-987654?json=true` devuelve `404` |

Laravel consulta ambos proveedores por HTTPS sin credenciales. El servicio limita el tiempo y los reintentos y guarda respuestas válidas en caché durante 60 minutos para Dog CEO y 5 para CATAAS. El endpoint propio responde `200` con el proveedor disponible si el otro falla. Si fallan ambos, devuelve `503` con un error por proveedor y los dos datos en `null`.

## Pruebas y documentación de la API

- **Scramble.** `/docs/api` permite explorar operaciones y `/docs/api.json` entrega OpenAPI. El contrato exportado también está en [docs/openapi.json](docs/openapi.json).
- **PHPUnit.** La suite se ejecuta con `php vendor/bin/phpunit --do-not-cache-result`. Requiere `.env.testing` y un esquema MySQL aislado `tienda_mascotas_api_test`. El guard de pruebas comprueba la conexión antes de permitir operaciones sobre la base.
- **Flet.** Desde `mobile/`, ejecuta `python -m unittest discover -s tests` en el entorno virtual. La suite incluye sesiones, permisos, validaciones, inventario, gráficos y actualizaciones.
- **Bruno e Insomnia.** Las dos herramientas aprobaron 40 peticiones y 41 aserciones cada una en la auditoría aislada. Usa las [colecciones](bruno/), la [exportación de Insomnia](insomnia/TiendaMascotas.postman_collection.json) y las [instrucciones de prueba](docs/PRUEBAS_CLIENTES.md). Guarda los accesos en variables privadas y ejecuta las pruebas de escritura en el entorno `Pruebas`.
- **Resultados de cierre.** Flet aprobó 145 pruebas y `pip check`. Laravel aprobó 118 pruebas con 2.450 aserciones. Una prueba de respaldo B2 quedó omitida porque requiere una instancia desechable de MariaDB con TLS. [Resultados Laravel y clientes API](docs/RESULTADOS_PRUEBAS.md) · [Control de Conocimiento](docs/CONTROL_CONOCIMIENTO.md)

## Despliegue e integraciones

- **Alwaysdata.** Sirve Breeze, Laravel y Scramble bajo HTTPS. El scheduler ejecuta la purga de tokens expirados. [Despliegue y configuración](docs/DESPLIEGUE.md)
- **Sentry.** Registra excepciones de producción con filtrado de datos. Se verificó un error controlado originado en la API.
- **Better Stack.** Recibe telemetría operativa de la API con método, ruta y estado HTTP. Se verificó la recepción de eventos.
- **Backblaze B2.** Se comprobó la carga, lectura y retirada de un objeto de verificación en el bucket privado.
- **Resend.** Se comprobó el envío y la recepción de un correo controlado desde el entorno desplegado. [Implementación y evidencias de integraciones](docs/INTEGRACIONES.md)

## Autoría

**Santiago Betancur Vanegas** · CEFIT · Fundamentos de Aplicaciones Móviles.
