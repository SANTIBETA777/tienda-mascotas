# Tienda de Mascotas

Proyecto académico del instrumento de evaluación **Conocimiento de Fundamentos de Aplicaciones Móviles**. La API REST permite gestionar un catálogo por categorías, controlar existencias mediante movimientos de inventario y consultar indicadores y recursos de mascotas. Breeze proporciona el registro y la sesión web. Sanctum autentica a los clientes de la API con tokens Bearer.

## Entregables — Instrumento Conocimiento

| Entregable | Enlace |
|---|---|
| **Repositorio GitHub** | [SANTIBETA777/tienda-mascotas](https://github.com/SANTIBETA777/tienda-mascotas) (público) |
| **Aplicación web en producción** | [Tienda de Mascotas](https://tienda-mascotas-santibeta.alwaysdata.net) |
| **API REST v1** | [URL base de la API](https://tienda-mascotas-santibeta.alwaysdata.net/api/v1) |
| **Documentación Scramble** | [Interfaz de la API](https://tienda-mascotas-santibeta.alwaysdata.net/docs/api) |
| **Documentación OpenAPI JSON** | [Especificación OpenAPI](https://tienda-mascotas-santibeta.alwaysdata.net/docs/api.json) |
| **Video explicativo** | [Ver video en Vidyard](https://share.vidyard.com/watch/ybs5cAscMpEGZ7MCZbjYkA) |
| **Presentación PowerPoint** | [Descargar presentación final](docs/Tienda_Mascotas_Presentacion_Final.pptx?raw=true) |

El docente puede consultar el repositorio y descargar la presentación sin invitación. Scramble y OpenAPI JSON en producción requieren iniciar sesión en la aplicación web con una cuenta de administrador. Las credenciales de evaluación se entregan al docente de forma privada en Q10.

`/api/v1` es el prefijo de la API. Consultarlo directamente devuelve `404`. Usa los endpoints descritos en la sección [API](#api).

## Tecnologías y requisitos

- PHP 8.3, Laravel 13, Composer, Breeze con Blade y Laravel Sanctum.
- MySQL con `pdo_mysql`, InnoDB y colación `utf8mb4_0900_ai_ci`. La configuración se verificó con MySQL 9.1.0 en WampServer.
- Eloquent, Form Requests y API Resources para persistencia, validación y respuestas JSON.
- PHPUnit para pruebas, Scramble para OpenAPI 3.1 y Bruno e Insomnia para verificar solicitudes.
- Node.js y npm se utilizan si vas a compilar los recursos de Vite.

## Instalación local y MySQL

1. Inicia MySQL en WampServer. Si la base local todavía no existe, créala desde HeidiSQL o el cliente MySQL.

   ```sql
   CREATE DATABASE IF NOT EXISTS tienda_mascotas_api
       CHARACTER SET utf8mb4 COLLATE utf8mb4_0900_ai_ci;
   ```

2. Instala las dependencias PHP y crea tu archivo local de entorno, solo si todavía no existe.

   ```powershell
   composer install
   if (!(Test-Path .env)) { Copy-Item .env.example .env }
   ```

3. Completa el usuario y la contraseña de MySQL en `.env`. La plantilla ya establece `DB_CONNECTION=mysql`, `DB_DATABASE=tienda_mascotas_api` y la colación. Si `APP_KEY` está vacía, ejecuta `php artisan key:generate`.
4. Verifica la conexión y aplica las migraciones pendientes.

   ```powershell
   php artisan tinker --execute="dump(DB::scalar('SELECT DATABASE()'));"
   php artisan migrate
   php artisan migrate:status
   ```

   El primer comando debe devolver `tienda_mascotas_api`. Usa las migraciones normales sobre una instalación existente para conservar sus datos.

5. Crea los dos usuarios de demostración, si todavía no existen.

   ```powershell
   php artisan db:seed --class=DemoUsersSeeder
   ```

   El seeder crea `administrador@example.test` y `empleado@example.test`. Pide las contraseñas mediante entrada oculta, exige al menos 12 caracteres y se detiene si alguna de las dos cuentas ya existe. El autorregistro web de demostración asigna el rol `empleado`. Habilítalo explícitamente con `DEMO_WEB_REGISTRATION=true` en local o testing.

6. Inicia el servidor con `php artisan serve`. La URL local habitual es `http://127.0.0.1:8000`. En WampServer, configura el sitio para servir desde `public/` y usa la dirección correspondiente.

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

### APIs públicas

| Proveedor | Petición de éxito | Caso de error |
|---|---|---|
| [Dog CEO](https://dog.ceo/dog-api/documentation/) | `GET https://dog.ceo/api/breeds/list/all` devuelve razas y subrazas en JSON | `GET https://dog.ceo/api/breed/raza-inexistente-987654/images/random` devuelve `404` |
| [CATAAS](https://cataas.com/doc.html) | `GET https://cataas.com/cat?json=true` devuelve metadatos y la URL de una imagen | `GET https://cataas.com/cat/etiqueta-inexistente-987654?json=true` devuelve `404` |

Laravel consulta ambos proveedores por HTTPS sin credenciales. El servicio limita el tiempo y los reintentos y guarda respuestas válidas en caché durante 60 minutos para Dog CEO y 5 para CATAAS. El endpoint propio responde `200` con el proveedor disponible si el otro falla. Si fallan ambos, devuelve `503` con un error por proveedor y los dos datos en `null`.

## Bruno

La colección [bruno](bruno/) ejecuta las 40 peticiones en orden con el entorno `Pruebas`. El servidor verifica que `.env.testing` apunte a `tienda_mascotas_api_test` antes de atender la API.

1. Con el esquema de pruebas ya creado y migrado, ejecuta `php artisan db:seed --class=DemoUsersSeeder --env=testing` una vez para crear las cuentas de demostración. El comando solicita una contraseña para cada rol.
2. Desde la raíz del proyecto inicia el servidor de pruebas y deja abierta esa terminal.

   ```powershell
   php -S 127.0.0.1:8010 -t public tests/Support/bruno-server.php
   ```

3. En la extensión Bruno de VS Code, selecciona `Pruebas` y guarda las contraseñas como `clave_admin` y `clave_empleado`.
4. Abre **Run Collection** desde la raíz de **Tienda de Mascotas**. Incluye todas las carpetas con las 40 peticiones seleccionadas y pulsa **Run**. Puedes repetir la ejecución con el mismo entorno y servidor.

El Runner muestra las aserciones HTTP de cada petición. El flujo comprueba el límite de acceso, elimina movimientos, producto y categoría, y cierra las dos sesiones. Las cuatro peticiones directas a Dog CEO y CATAAS requieren acceso a internet.

## Pruebas manuales en Insomnia

1. Abre Laravel en local. Importa `http://127.0.0.1:8000/docs/api.json` mediante **Import → URL** y genera las solicitudes desde la pestaña **Spec** si tu versión lo permite. También puedes crearlas a partir de la tabla de endpoints. [Guía de importación de Insomnia](https://developer.konghq.com/how-to/import-an-api-spec/)
2. Crea un entorno local con `base_url`, `categoria_id`, `producto_id` y `movimiento_id`. Guarda `token_admin` y `token_empleado` como variables privadas. Para las rutas protegidas, selecciona **Bearer Token** y usa la variable del rol correspondiente.
3. Envía `POST /api/v1/login` dos veces, una por rol, con `email`, `password` y `device_name`. Debe responder `200`. Guarda `access_token` y comprueba el `role` de cada cuenta con `GET /api/v1/me`.
4. Con el administrador, crea una categoría y un producto con stock `0`. Espera `201` y guarda los ID. Puedes usar `{"nombre":"Alimentos de demostración","tipo_mascota":"Perro"}` para la categoría y `{"nombre":"Alimento seco","marca":"Purina","precio":"123.40","stock":0,"categoria_id":1}` para el producto, sustituyendo `1` por el ID devuelto.
5. Con el empleado, envía una entrada de `10` y una salida de `2` para ese producto. Usa `producto_id`, `tipo`, `cantidad` y `motivo` en el cuerpo. Las dos altas devuelven `201`. El producto debe quedar con stock `8`. Filtra los movimientos por su `producto_id` y consulta `/api/v1/resumen`.
6. Envía dos veces `{"stock":12}` a `PATCH /api/v1/productos/{producto}/stock` con el empleado. Ambas responden `200`, y el listado de movimientos debe mostrar una sola entrada de ajuste de `4`. Cambiar el nombre mediante el PATCH general con ese mismo token devuelve `403`.
7. Reproduce los casos de seguridad de la tabla siguiente. Para ver `204`, elimina la salida de demostración como administrador y comprueba que se restituyen sus unidades. También puedes verificar `204` con el logout del empleado una vez concluida la prueba.

| Código | Cómo reproducirlo |
|---|---|
| `200` | Consulta `/api/v1/me` con un token válido. |
| `201` | Registra un movimiento con datos válidos y existencias suficientes si es una salida. |
| `204` | Elimina la salida de demostración como administrador o envía `POST /api/v1/logout` con un token válido. |
| `401` | Consulta `/api/v1/me` sin Bearer. |
| `403` | Envía `PATCH /api/v1/productos/{producto}` con un token de empleado y un ID existente. |
| `404` | Consulta `/api/v1/productos/9223372036854775807` con un token válido. |
| `422` | Envía credenciales incorrectas al login con `device_name`, o intenta registrar una salida mayor que el stock. |
| `429` | Deja pasar al menos 60 segundos sin usar el login. Desde la misma IP, envía cinco solicitudes de login con datos inválidos dentro de un minuto y comprueba `422` en cada una. Envía la sexta en esa ventana. Debe devolver `429` y `Retry-After`. |

En Bruno, `seguridad` incluye las solicitudes para estos errores. Las dos últimas preparan y comprueban el `429`. El límite de login es de cinco solicitudes por minuto por IP, incluidos los inicios de sesión válidos.

Categorías, productos, movimientos de inventario y resumen comparten un límite de 60 solicitudes por minuto por usuario autenticado. Cuando se agota, la API devuelve `429` en JSON y la cabecera `Retry-After` indica cuántos segundos esperar. Las rutas de sesión y recursos externos conservan sus límites independientes.

## Scramble y pruebas automatizadas

- Abre `/docs/api` para la vista navegable y `/docs/api.json` para OpenAPI. El acceso local está habilitado. Fuera de local, el gate `viewApiDocs` exige una sesión web de administrador.
- Consulta las rutas con `php artisan route:list --path=api/v1 -v`. Ejecuta `php artisan scramble:analyze --env=testing --fail-on-empty` para revisar la especificación una vez preparado el entorno de pruebas.

Crea un esquema independiente `tienda_mascotas_api_test` con InnoDB, `utf8mb4` y `utf8mb4_0900_ai_ci`. Usa una cuenta MySQL con permisos limitados a ese esquema y crea un `.env.testing` local con `APP_ENV=testing`, `APP_DEBUG=false`, `APP_KEY`, `DB_CONNECTION=mysql`, `DB_DATABASE=tienda_mascotas_api_test` y sus valores de conexión. Si la clave de pruebas está vacía, usa `php artisan key:generate --env=testing` después de comprobar que existe `.env.testing`.

```powershell
php artisan tinker --env=testing --execute="dump(DB::scalar('SELECT DATABASE()'));"
# Continúa solo si el resultado es tienda_mascotas_api_test.
php artisan migrate --env=testing
php vendor/bin/phpunit --testdox --do-not-cache-result --stop-on-error
```

Las pruebas Feature validan la conexión activa antes de tocar datos y revierten sus registros de prueba mediante transacciones. Las pruebas de proveedores usan `Http::fake()`.

## Despliegue e integraciones

- [Despliegue, migraciones, HTTPS, scheduler y reversión](docs/DESPLIEGUE.md).
- [Sentry, Better Stack, Backblaze B2 y Resend](docs/INTEGRACIONES.md).
- [Bruno completo, humo, Insomnia y contratos externos](docs/PRUEBAS_CLIENTES.md).
- [Entrega académica y estado verificado](docs/ENTREGA_CONOCIMIENTO.md).
- [Resultados y códigos HTTP observados](docs/RESULTADOS_PRUEBAS.md).

El proyecto separa las rutas versionadas y controladores API de las sesiones web de Breeze. Form Requests validan entradas, las políticas aplican roles, los recursos definen la respuesta y un servicio concentra las transacciones de inventario. Laravel es el único punto de acceso de la futura aplicación móvil.

La URL pública y las pruebas remotas de los servicios se registran al verificarlas. Configura `APP_ENV=production`, URL HTTPS, secretos privados y una clave de aplicación estable. Aprovisiona el primer administrador con `php artisan usuarios:aprovisionar-administrador`. Mantén el acceso a Scramble mediante la sesión web de administrador.
