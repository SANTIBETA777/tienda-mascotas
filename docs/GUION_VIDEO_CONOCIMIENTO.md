# Guion para el video de Conocimiento

Duración objetivo de 13 a 14 minutos. Usa VS Code con Bruno para el ensayo y las operaciones de escritura. Usa el navegador para Alwaysdata, Scramble y Sentry.

## Antes de pulsar Grabar

1. En VS Code, abre el proyecto `C:\wamp64\www\tienda-mascotas`. En Bruno, abre la colección desde la carpeta `bruno` y selecciona **Pruebas**. El origen es `http://127.0.0.1:8010`.
2. Abre [la comprobación local del router](http://127.0.0.1:8010/__bruno/ready). Debe responder `200` con la base `tienda_mascotas_api_test`. Si ya respondió, reutiliza el servidor activo. Para iniciarlo tras reiniciar Windows, usa `php -S 127.0.0.1:8010 -t public tests/Support/bruno-server.php` desde la raíz. El router exige el identificador de corrida para las peticiones de la API y reserva su propio endpoint de salud.
3. Verifica en privado que Bruno tenga `clave_admin` y `clave_empleado` guardadas como secretos del entorno **Pruebas**. Usa las cuentas de demostración ya aprovisionadas. Si ambas cuentas aún faltan, el seeder `php artisan db:seed --class=DemoUsersSeeder --env=testing` permite crearlas con entrada oculta después de confirmar el esquema de pruebas.
4. En la raíz **Tienda de Mascotas**, abre **Run Collection**, selecciona las 40 peticiones y ejecuta un ensayo completo. Empieza siempre por **Login de administrador**. El script inicia otra corrida, limpia las variables transitorias y aísla las cuotas del ensayo anterior. La colección obtiene tokens e IDs y crea sus propios datos. Deja que llegue hasta **Cerrar sesiones de empleado y administrador** antes de iniciar otra corrida.
5. Si interrumpes después de crear datos, termina las peticiones aplicables de **limpieza** con los IDs de esa corrida antes de iniciar otro login. El producto de la corrida se puede reconocer por el sufijo generado. Para grabar un ensayo nuevo, evita duplicar las altas o los logins durante la misma corrida. Ejecuta los pasos 29–31 juntos dentro del mismo minuto.
6. Antes de compartir pantalla, abre la sesión web administrativa de Alwaysdata si dispones de ella y deja Sentry abierto en el evento indicado abajo. En Bruno muestra estados, aserciones y los JSON de catálogo o perfil. Mantén fuera de la captura los cuerpos de login, las cabeceras Authorization, los secretos del entorno y la pestaña de cookies.

## Recorrido de 13 a 14 minutos

| Tiempo | Acción y explicación |
| --- | --- |
| 0:00–0:45 | Abre la portada. Presenta el instrumento Conocimiento, el backend y los roles administrador y empleado. |
| 0:45–2:30 | En Bruno, abre `autenticacion` y ejecuta 1–5. Muestra los estados de login y el rol en el perfil. Explica que Sanctum emite el Bearer y Bruno lo guarda como variable de ejecución. |
| 2:30–5:30 | Ejecuta 6–25. Abre `categorias`, `productos`, `movimientos-inventario` y `resumen`. Enfócate en altas `201`, PUT y PATCH, el ajuste a 12 unidades, entrada y salida, indicadores, y el contenido de `data`, `meta` y `links` en los filtros. Los pasos 17 y 21 corren después de generar los registros que deben aparecer. |
| 5:30–6:45 | Abre `seguridad` y ejecuta 26–31. Explica falta de token, rol insuficiente, recurso ausente, credenciales inválidas y cuota de cinco intentos. En el `429`, muestra `Retry-After`. |
| 6:45–8:15 | Abre `apis-publicas` y ejecuta 32–36. Muestra razas y subrazas, metadatos de imagen y los dos `404`. Explica cómo Laravel normaliza y combina proveedores. Para el `503` controlado, muestra `test_nontransient_errors_return_503_without_retries_or_upstream_messages()` en `tests/Feature/RecursosMascotasTest.php`. |
| 8:15–9:00 | Abre `limpieza` y ejecuta 37–40. Explica la restitución de existencias al revertir una salida y la revocación de tokens en logout. Para mostrar que un token revocado obtiene `401`, abre `test_rejects_a_revoked_token()` en `tests/Feature/AuthenticationTest.php`. |
| 9:00–11:20 | En VS Code, sigue GET productos desde la ruta hasta su JSON. Muestra también las reglas de stock, la Policy y la integración de proveedores con los archivos de la tabla siguiente. |
| 11:20–12:25 | En el navegador, muestra el estado público y abre Scramble desde una sesión web de administrador. Muestra la ruta de productos, los parámetros de paginación y el esquema Bearer. Limita la demostración en producción a lectura. |
| 12:25–13:45 | En Sentry, muestra el evento guardado y vuelve al resumen del Runner. Cierra con una frase sobre validación, roles y manejo de fallos de proveedores. |

Para ahorrar tiempo, puedes mostrar en el Runner el resumen del ensayo para las peticiones repetitivas y reservar la ejecución en pantalla para las respuestas que vas a explicar. Si ejecutas manualmente, conserva el orden que sigue.

## Orden exacto en Bruno

| Orden | Carpeta | Petición | HTTP esperado |
| ---: | --- | --- | ---: |
| 1 | `autenticacion` | Login de administrador | 200 |
| 2 | `autenticacion` | Login de empleado | 200 |
| 3 | `autenticacion` | Consultar mi perfil | 200 |
| 4 | `autenticacion` | Consultar el alias de perfil | 200 |
| 5 | `autenticacion` | Registrar una cuenta de empleado | 201 |
| 6 | `categorias` | Listar categorías con paginación | 200 |
| 7 | `categorias` | Crear categoría de demostración | 201 |
| 8 | `categorias` | Consultar categoría | 200 |
| 9 | `categorias` | Reemplazar categoría con PUT | 200 |
| 10 | `categorias` | Editar descripción de categoría con PATCH | 200 |
| 11 | `productos` | Listar productos con paginación | 200 |
| 12 | `productos` | Crear producto de demostración | 201 |
| 13 | `productos` | Consultar producto | 200 |
| 14 | `productos` | Reemplazar producto con PUT | 200 |
| 15 | `productos` | Editar nombre de producto con PATCH | 200 |
| 16 | `productos` | Fijar stock absoluto como empleado | 200 |
| 17 | `productos` | Filtrar por tipo de mascota marca y disponibilidad | 200 |
| 18 | `movimientos-inventario` | Listar movimientos con paginación | 200 |
| 19 | `movimientos-inventario` | Registrar entrada de inventario | 201 |
| 20 | `movimientos-inventario` | Registrar salida de inventario | 201 |
| 21 | `movimientos-inventario` | Filtrar movimientos por producto tipo y fechas | 200 |
| 22 | `movimientos-inventario` | Consultar el movimiento seleccionado | 200 |
| 23 | `movimientos-inventario` | Reemplazar la salida con PUT | 200 |
| 24 | `movimientos-inventario` | Editar motivo del movimiento con PATCH | 200 |
| 25 | `resumen` | Consultar indicadores del inventario | 200 |
| 26 | `seguridad` | 401 - Consultar perfil sin token | 401 |
| 27 | `seguridad` | 403 - Empleado intenta editar el producto | 403 |
| 28 | `seguridad` | 404 - Consultar identificador inexistente | 404 |
| 29 | `seguridad` | 422 - Login con credenciales incorrectas | 422 |
| 30 | `seguridad` | Preparar 429 - Completar la ventana de cinco intentos | 422 |
| 31 | `seguridad` | 429 - Enviar tras cinco intentos de login | 429 |
| 32 | `apis-publicas` | Dog CEO - Razas y subrazas | 200 |
| 33 | `apis-publicas` | Dog CEO - Raza inexistente | 404 |
| 34 | `apis-publicas` | CATAAS - Metadatos de una imagen | 200 |
| 35 | `apis-publicas` | CATAAS - Etiqueta inexistente | 404 |
| 36 | `apis-publicas` | Tienda de Mascotas - Recursos externos | 200 con al menos un proveedor. 503 si fallan ambos |
| 37 | `limpieza` | Eliminar la salida de demostración y revertir su efecto | 204 |
| 38 | `limpieza` | Eliminar producto de demostración | 204 |
| 39 | `limpieza` | Eliminar categoría de demostración sin productos | 204 |
| 40 | `limpieza` | Cerrar sesiones de empleado y administrador | 204 ambos |

## Archivos y métodos para mostrar en VS Code

| Archivo | Método o bloque |
| --- | --- |
| `routes/api.php` | `Route::prefix('v1')`, `auth:sanctum`, `throttle:auth-public`, grupo de operaciones y PATCH de stock. |
| `app/Http/Controllers/Api/V1/AuthController.php` | `login()`, `tokenResponse()`, `me()` y `logout()`. |
| `app/Http/Controllers/Api/V1/CategoriaController.php` | `index()`, `store()`, `show()`, `update()` y `destroy()`. |
| `app/Http/Controllers/Api/V1/ProductoController.php` | `index()` para filtros y paginación, `store()`, `show()`, `update()`, `updateStock()` y `destroy()`. |
| `app/Http/Controllers/Api/V1/MovimientoInventarioController.php` | `index()`, `store()`, `show()`, `update()` y `destroy()`. |
| `app/Http/Controllers/Api/V1/ResumenController.php` | `__invoke()` para los indicadores. |
| `app/Http/Requests/Api/V1/LoginRequest.php` | `rules()` para correo, contraseña y nombre del dispositivo. |
| `app/Http/Requests/CatalogoIndexRequest.php` | `rules()` y `perPage()` para los parámetros de paginación. |
| `app/Http/Requests/IndexProductoRequest.php` | `rules()` y `disponible()` para filtros. |
| `app/Http/Requests/IndexMovimientoRequest.php` | `rules()` para producto, tipo y fechas. |
| `app/Http/Requests/StoreCategoriaRequest.php` y `app/Http/Requests/UpdateCategoriaRequest.php` | `rules()` en cada archivo. |
| `app/Http/Requests/StoreProductoRequest.php` y `app/Http/Requests/UpdateProductoRequest.php` | `rules()` en cada archivo. |
| `app/Http/Requests/UpdateProductoStockRequest.php` | `rules()` y `after()` para el stock absoluto y los campos admitidos. |
| `app/Http/Requests/StoreMovimientoRequest.php` y `app/Http/Requests/UpdateMovimientoRequest.php` | `rules()` en cada archivo. |
| `app/Http/Resources/CategoriaResource.php`, `app/Http/Resources/ProductoResource.php` y `app/Http/Resources/MovimientoInventarioResource.php` | `toArray()` en cada archivo. Prioriza el de producto. |
| `app/Policies/CatalogoPolicy.php` | `update()` y `updateStock()` para el contraste entre edición y ajuste de stock. |
| `app/Policies/MovimientoInventarioPolicy.php` | `create()`, `update()` y `delete()` para permisos de inventario. |
| `app/Http/Controllers/Api/V1/RecursosMascotasController.php` | `__invoke()` para respuestas completas, parciales y de indisponibilidad. |
| `app/Services/RecursosMascotas.php` | `razas()`, `gato()` y `consultar()` para normalización, caché, timeout y reintentos. |

## Pantallas de producción

- Abre el estado público de Alwaysdata. El endpoint debe responder `200`. [Estado de la API](https://tienda-mascotas-santibeta.alwaysdata.net/ready)
- Con sesión web de administrador, abre Scramble y su JSON. Deben devolver `200` para ese rol. Una ventana privada sin sesión recibe `403` en ambas rutas. [Interfaz Scramble](https://tienda-mascotas-santibeta.alwaysdata.net/docs/api) · [OpenAPI JSON](https://tienda-mascotas-santibeta.alwaysdata.net/docs/api.json)
- En Sentry, proyecto **tienda-mascotas-api**, busca el evento `959ae87711294ae096c06e33d9793f52`. Fue una `RuntimeException` controlada en `GET /api/v1/recursos-mascotas`, con HTTP `500`, entorno `production` y nivel `error`. Muestra el evento histórico con la prueba documentada. [Resultados de la auditoría](RESULTADOS_PRUEBAS.md#auditoría-final-de-conocimiento)

## Resultado del ensayo del 1 de diciembre de 2026

- **Router Bruno.** El PHP que ocupaba 8010 devolvía `404` en `/__bruno/ready`. Lo sustituí por el router de pruebas. Este devolvió `200` con el esquema `tienda_mascotas_api_test`, rechazó con `400` una petición sin identificador de corrida y devolvió `401` en el perfil con un identificador válido y sin Bearer.
- **Bruno CLI 4.4.0.** Pasaron las 40 peticiones y las 41 pruebas con los valores del entorno **Pruebas** y dos cuentas sintéticas temporales. La secuencia incluyó `401`, `403`, `404`, `422` y `429`. Dog CEO y CATAAS dieron `200` y `404` en sus consultas directas. El endpoint propio dio `200`. La limpieza devolvió `204` y el cierre de los dos roles dejó cero tokens activos de esas cuentas. Las cuentas temporales se retiraron. Se verificó que las dos cuentas de grabación siguen presentes en la base de pruebas.
- **PHPUnit 12.5.45.** 110 pruebas aprobadas, 2.387 aserciones y una prueba omitida por requerir la instancia TLS desechable de la integración B2. La suite comprobó, entre otros casos, la revocación del token, los filtros y el acceso a Scramble por rol en el entorno de pruebas.
- **Alwaysdata.** `GET /up`, `GET /ready` y `GET /login` devolvieron `200`. El perfil y los recursos externos devolvieron `401` sin Bearer. Scramble y su JSON devolvieron `403` sin sesión. El `200` de Scramble con una sesión administrativa y el evento de Sentry proceden de la auditoría previa. Durante este ensayo se hicieron consultas de solo lectura y sin sesión.
