# Resultados de pruebas

## PHPUnit

La ejecución completa sobre `tienda_mascotas_api_test` aprobó **99 pruebas y 2.096 aserciones**. Las pruebas cubren autenticación y permisos, inventario, paginación, OpenAPI, proveedores simulados y preparación de producción. La suite inicial dependía de una base sin cuentas. Se ajustaron los casos para respetar las cuentas de Bruno y revertir sus propios cambios en transacciones.

## Bruno

El motor de la extensión instalada aprobó **40 peticiones y 41 aserciones**. El servidor temporal verificó `tienda_mascotas_api_test` antes de recibir solicitudes. Los logins y la limpieza dejaron dos cuentas de prueba y cero categorías, productos, movimientos o tokens temporales.

| Petición | HTTP observado | Resultado |
|---|---|---|
| 01 Login de administrador | `200` | Aprobada |
| 02 Login de empleado | `200` | Aprobada |
| 03 Consultar mi perfil | `200` | Aprobada |
| 04 Consultar el alias de perfil | `200` | Aprobada |
| 05 Registrar una cuenta de empleado | `201` | Aprobada |
| 06 Listar categorías con paginación | `200` | Aprobada |
| 07 Crear categoría de demostración | `201` | Aprobada |
| 08 Consultar categoría | `200` | Aprobada |
| 09 Reemplazar categoría con PUT | `200` | Aprobada |
| 10 Editar descripción de categoría con PATCH | `200` | Aprobada |
| 11 Listar productos con paginación | `200` | Aprobada |
| 12 Crear producto de demostración | `201` | Aprobada |
| 13 Consultar producto | `200` | Aprobada |
| 14 Reemplazar producto con PUT | `200` | Aprobada |
| 15 Editar nombre de producto con PATCH | `200` | Aprobada |
| 16 Fijar stock absoluto como empleado | `200` | Aprobada |
| 17 Filtrar por tipo de mascota marca y disponibilidad | `200` | Aprobada |
| 18 Listar movimientos con paginación | `200` | Aprobada |
| 19 Registrar entrada de inventario | `201` | Aprobada |
| 20 Registrar salida de inventario | `201` | Aprobada |
| 21 Filtrar movimientos por producto tipo y fechas | `200` | Aprobada |
| 22 Consultar el movimiento seleccionado | `200` | Aprobada |
| 23 Reemplazar la salida con PUT | `200` | Aprobada |
| 24 Editar motivo del movimiento con PATCH | `200` | Aprobada |
| 25 Consultar indicadores del inventario | `200` | Aprobada |
| 26 401 - Consultar perfil sin token | `401` | Aprobada |
| 27 403 - Empleado intenta editar el producto | `403` | Aprobada |
| 28 404 - Consultar identificador inexistente | `404` | Aprobada |
| 29 422 - Login con credenciales incorrectas | `422` | Aprobada |
| 30 Preparar 429 - Completar la ventana de cinco intentos | `422` | Aprobada |
| 31 429 - Enviar tras cinco intentos de login | `429` | Aprobada |
| 32 Dog CEO - Razas y subrazas | `200` | Aprobada |
| 33 Dog CEO - Raza inexistente | `404` | Aprobada |
| 34 CATAAS - Metadatos de una imagen | `200` | Aprobada |
| 35 CATAAS - Etiqueta inexistente | `404` | Aprobada |
| 36 Tienda de Mascotas - Recursos externos | `200` | Aprobada |
| 37 Eliminar la salida de demostración y revertir su efecto | `204` | Aprobada |
| 38 Eliminar producto de demostración | `204` | Aprobada |
| 39 Eliminar categoría de demostración sin productos | `204` | Aprobada |
| 40 Cerrar sesiones de empleado y administrador | `204` | Aprobada |

El caso 40 incluye los cierres de ambos roles. Dog CEO y CATAAS también devolvieron `200` por cURL con TLS válido. La API de la tienda devolvió `200`, con datos de ambos proveedores y un objeto de errores vacío.

## Herramientas y evidencias

- En una instancia temporal de MariaDB 11.8.9, la suite corregida aprobó **99 pruebas y 2.096 aserciones**. En otra instancia temporal, MySQL 9.1.0 aprobó la prueba específica de precio negativo con **2 aserciones**. La prueba espera el código `4025` en MariaDB o `3819` en MySQL y comprueba que el producto no se guardó.
- En Alwaysdata se verificaron SSH, PHP 8.4.28, Composer 2.11.3 y el acceso HTTPS saliente a Dog CEO y CATAAS (ambos `200`). Las **9 migraciones** se aplicaron a la base de producción vacía con una sesión MariaDB cifrada y verificada.
- `npm ci` y `npm run build` con Node 24.22.3 y npm 11.19.1 generaron el manifiesto. Scramble exportó 26 operaciones sin tipos desconocidos.
- En un clon local limpio de `c2371d5` sin `.env`, `vendor` ni `node_modules` se instalaron las dependencias desde los dos locks. Pasaron los requisitos PHP de producción y el manifiesto de Vite coincidió por SHA-256 con el de una compilación aislada anterior. Vite necesitó acceso HTTPS para descargar Instrument Sans. `composer audit --locked` y `npm audit` no reportaron vulnerabilidades. PHP comprobó el acceso de escritura a `storage` y `bootstrap/cache` en el equipo local.
- Insomnia queda en formato Postman v2.1. Se comprobó estructura, 40 operaciones y credenciales por variable. La ejecución del importador gráfico sigue pendiente.
- Las pruebas de extremo a extremo de Sentry, Better Stack, Backblaze B2 y Resend dependen de un entorno externo autorizado. El código de preparación y los comandos verificados por inspección están en [INTEGRACIONES.md](INTEGRACIONES.md).
- Colección de humo: ocho peticiones y ocho aserciones con administrador, y ocho con empleado. Los dos tokens se revocaron y los conteos volvieron al estado inicial.

## Humo en producción

El release `7396a30` se verificó mediante un cliente HTTPS automatizado con los flujos de `bruno-humo` y comprobaciones web adicionales. Las respuestas coincidieron con lo esperado en **38 comprobaciones HTTP**.

Al finalizar había un usuario administrador y uno empleado. La base tenía cero tokens de acceso, categorías, productos o movimientos de inventario.

| Flujo | Resultado HTTP |
|---|---|
| Redirección de HTTP y salud HTTPS | `301` a HTTPS. `/up` y `/ready` devuelven `200` |
| Humo API por rol | Login, salud, perfil, productos, resumen y recursos `200`. Logout `204`. Reutilizar el token devuelve `401` |
| Dog CEO y CATAAS desde Laravel | Recursos `200` con objeto de errores vacío para ambos roles |
| Aprovisionamiento | Administrador por el comando oficial. Alta del empleado por API `201` y revocación del token de alta `204` |
| Breeze | Formularios y dashboard `200`, login y logout `302`, registro público `403` |
| Scramble | Administrador `200` para interfaz y JSON de 26 operaciones. Empleado e invitado `403` |
| Raíz pública | `/.env`, `/.git/config` y `/composer.json` devuelven `404` |

## Sentry en validación local

| Comprobación | Resultado |
|---|---|
| Suite en MariaDB 11.8.9 con PHP 8.4.0 | 101 pruebas y 2.112 aserciones aprobadas |
| Suite en MySQL 9.1.0 con PHP 8.3.27 | 101 pruebas y 2.112 aserciones aprobadas |
| Transporte y privacidad | El cliente del SDK usó un transporte simulado. El evento serializado conservó el entorno y el release. Se descartaron los datos sensibles de prueba y se verificó el bloqueo fuera de producción o con la protección de argumentos desactivada. |
| Plataforma | `composer check-platform-reqs --no-dev` pasó con PHP 8.4.0. Se generó y retiró la caché de configuración en la copia aislada. En Alwaysdata, el SDK ya instalado ocupa 1,8 MB y PHP 8.4.28 CLI informa `zend.exception_ignore_args=Off`. |

Cada suite usó su propia instancia temporal y el esquema `tienda_mascotas_api_test`. La validación local usó un transporte simulado. El siguiente apartado registra la evidencia real de producción.

## Sentry en producción

Se activó el release `d7b566023eca2480b4308f24b1353ac58cc37368` el 30/11/2026 a las 11:25 de Bogotá. La versión base `7396a30` queda disponible para reversión.

| Comprobación | Evidencia |
|---|---|
| Ingesta y panel | HTTP `200` para el evento `7ea792cc4e72402fb3ceb7b666fb91c6`. El estudiante confirmó el evento en el panel, en `production` y con el release esperado. |
| Privacidad | El transporte recibió el evento filtrado con mensaje genérico y clase `RuntimeException`. Solicitud, usuario, contextos, datos extra, trazas y breadcrumbs ausentes. |
| API y salud HTTPS | `/up`, `/ready`, perfil, catálogo, resumen y recursos externos devolvieron `200`. Ambos roles cerraron el token temporal con `204`. Su reutilización devolvió `401`. |
| Breeze y Scramble | Formulario público con CSRF y cookie `Secure`, `HttpOnly`, `SameSite=Lax`. Recurso CSS compilado `200`. El kernel del release verificó dashboard `200` para ambos roles y Scramble `200` para administrador y `403` para empleado. El OpenAPI conservó 26 operaciones y el acceso público a Scramble devolvió `403`. |
| MariaDB y configuración | Sesión TLS activa en la misma base. Se conservaron las dos cuentas y los valores de entorno previos, incluido `APP_KEY`. Quedaron cero tokens temporales de la comprobación. |
| Scheduler | Cinco ejecuciones consecutivas, de 11:33 a 11:37 de Bogotá, con código `0` y sin errores. Laravel programó la purga para las 19:00 de Bogotá. La revisión ocurrió antes de esa hora. |

## Better Stack en validación local

| Comprobación | Resultado |
|---|---|
| MariaDB 11.8.9 y PHP 8.4.0 | **104 pruebas y 2.130 aserciones aprobadas** |
| MySQL 9.1.0 y PHP 8.3.27 | **104 pruebas y 2.130 aserciones aprobadas** |
| Canal real de Laravel y transporte simulado | Se envían solo los campos permitidos. El cuerpo, las cookies, la consulta y el token Sanctum ficticios quedaron excluidos. Solo las plantillas de rutas registradas se admitieron. |
| Continuidad y respaldo | Se simularon `402`, `403`, `500` y error de conexión. La API conservó su respuesta y cada evento admitido quedó en el archivo local. |
| Volumen y señal de prueba | Se comprobó el bloqueo al llegar al límite horario, el reinicio en la siguiente hora UTC y la aceptación de la señal solo con HTTP `202`. |
| Formulario seguro | Windows Forms validó un token ficticio, el campo oculto y el destino permitido sin conectar por SSH. Pasó la sintaxis del código PHP que guardará la credencial. |

Las suites usaron exclusivamente `tienda_mascotas_api_test` en dos instancias temporales con almacenamiento separado. Pint pasó. Se corrigió un simulador de logging preexistente para que contemplara el canal nuevo y siguiera comprobando las advertencias de proveedores.

## Better Stack en producción

El release `better-stack-3af7419910a2130fcfe537a387d7a31712877792` quedó activo el 30/11/2026 a las 14:28:37 de Bogotá. Comparte almacenamiento con el release de Sentry, que se conserva para reversión. Se comprobó que los valores de entorno previos permanecieron iguales, salvo la configuración nueva de ingestión de Better Stack. Los permisos del entorno y de su caché de configuración son `0600`.

Antes del reinicio, Apache apuntaba a `current/public` y el enlace ya resolvía el candidato. PHP 8.4.28 FastCGI seguía sirviendo código previamente cacheado del release de Sentry para la sonda. OPcache aún contenía el front controller y el bootstrap anteriores. FastCGI tenía `realpath_cache_ttl=120`, OPcache activo, `opcache.validate_timestamps=1` y `opcache.revalidate_path=0`. La inspección del candidato en CLI confirmó las cachés de configuración y rutas, el middleware `LogApiRequests` y el canal Monolog. Tras el reinicio confirmado en Alwaysdata cambiaron el proceso FastCGI y las entradas de OPcache observadas. La sonda y el front controller cargaron la versión candidata. Se conservaron las directivas PHP.

| Comprobación | Evidencia |
|---|---|
| Señal controlada | El canal de Laravel recibió HTTP `202` para `integracion.academica` el 30/11/2026 a las 12:51 de Bogotá. El estudiante confirmó la señal en Live Tail. |
| Privacidad | La señal transmitió fecha y mensaje fijo. El evento de API admite fecha UTC, mensaje fijo, método, plantilla de ruta registrada y código HTTP. Las pruebas aisladas comprobaron la exclusión de datos sensibles. |
| Salud pública y autenticación | `/up`, `/ready` y `/login` devolvieron `200` con TLS válido después de retirar la sonda. El registro público y Scramble anónimo devolvieron `403`. `GET /api/v1/me` sin token devolvió `401` y, en el intento previo, `POST /api/v1/login` con un JSON vacío devolvió `422`. |
| API, Breeze y Scramble por rol | En el kernel del candidato, dashboard, perfil, catálogo y resumen devolvieron `200` para ambos roles. Scramble y su JSON devolvieron `200` para administrador y `403` para empleado. El contrato mantuvo 26 operaciones. Por HTTPS, el formulario de Breeze incluyó CSRF, cookie `Secure`, `HttpOnly`, `SameSite=Lax` y estilos integrados. La hoja del manifiesto Vite devolvió `200` con MIME `text/css`. |
| MariaDB y Sentry | Se confirmó la conexión TLS a la base de producción y la configuración activa de Sentry en el candidato. Se conservaron el release de Sentry y la protección de argumentos de excepción de PHP. |
| Scheduler | La tarea 40558 terminó con código `0` a las 14:26:59 y 14:27:59 de Bogotá durante la activación final. `schedule:list` confirmó `sanctum:prune-expired --hours=24` a las 19:00 de Bogotá. |
| Registro `api.request` | Una solicitud HTTPS real a `GET /api/v1/me` devolvió `401` y dejó su respaldo local a las 14:22:34 de Bogotá. Una sonda privada ejecutó el mismo flujo en FastCGI a las 14:22:36 y capturó HTTP `202` de Better Stack para `api.request`. El estudiante vio ambos eventos en Live Tail. |
| Reversión | Un primer reinicio resolvió la ejecución de PHP. Una comprobación que buscaba el CSS de Vite en el formulario de login activó una reversión preventiva. El formulario usa estilos integrados. Se corrigió la comprobación para consultar el CSS desde su manifiesto, se reinició FastCGI de nuevo y se aprobaron todos los controles. Se retiró la sonda temporal y su URL devolvió `404`. |

## Backblaze B2 en validación local

| Comprobación | Resultado |
|---|---|
| Suite de regresión en MariaDB 11.8.9 y PHP 8.3.27 | 109 pruebas y 2.160 aserciones aprobadas, incluidas cinco pruebas de B2 sin acceso a la red. |
| Restauración sintética en MariaDB 11.8.9 | Una prueba y 23 aserciones aprobadas. La exportación y la importación usaron TLS verificado y usuarios separados. Se cifró con `rage` 0.12.1, compatible con el formato `age`, y se validó el SHA-256 del artefacto antes de recuperar los datos. |
| Datos recuperados | Se reconstruyeron categoría, producto y movimiento con sus relaciones, incluida la referencia al usuario. Las ocho tablas operativas excluidas conservaron su estructura y quedaron vacías. |
| Almacenamiento simulado | Se comprobó la versión exacta del objeto de prueba, su borrado y su ausencia. Se verificaron el contenido del respaldo cifrado, el límite de acceso al endpoint, el bloqueo concurrente, la limpieza en fallos y la ausencia de detalles sensibles en los mensajes. |

El origen y el destino fueron esquemas desechables en una instancia local con puerto temporal. El transporte S3 de estas pruebas automatizadas fue simulado.

## Backblaze B2 con datos sintéticos en el bucket real

El 30/11/2026 a las 18:44 de Bogotá se usó el bucket privado en `us-east-005` con una clave temporal restringida a `verificacion/`. La ventana de Windows recibió las credenciales ocultas y el disco dedicado de Laravel ejecutó las peticiones TLS a B2. `B2_BACKUP_ENABLED` permaneció deshabilitado. La exportación se hizo con una configuración de prueba en memoria y un receptor local para reutilizar el código de respaldo sin escribir en el prefijo de producción.

| Evidencia | Objeto de prueba | Respaldo sintético |
|---|---|---|
| Tamaño | 42 bytes | 2.407 bytes |
| Subida y descarga de la versión | HTTP `200` / `200` | HTTP `200` / `200` |
| Integridad | SHA-256 coincide | SHA-256 coincide |
| Privacidad | Acceso anónimo `401`, TLS válido, SSE-B2 `AES256` | Acceso anónimo `401`, TLS válido, SSE-B2 `AES256` |
| Limpieza | Borrado por versión `204`, listado `200` con cero versiones y marcadores | Borrado por versión `204`, listado `200` con cero versiones y marcadores |

La huella del respaldo descargado fue `9dd6aa6a4e6eac13753ae798891757c1662e603cb0e05bdc6762366ea39b326b`. Artisan verificó la huella contra el original. Después se validó el flujo gzip y se restauró en un esquema inicialmente vacío con un usuario exclusivo y TLS verificado. Se recuperaron 13 tablas, un usuario sintético, una categoría, un producto y dos movimientos. Las tres claves foráneas se conservaron, el stock de 7 coincidió con el saldo de movimientos y las ocho tablas operativas quedaron vacías.

El estudiante confirmó la regla guardada en el panel. Para `respaldos/` se oculta a los 28 días y se elimina la versión oculta un día después. La clave temporal se usó sin permisos adicionales.

## Backblaze B2 en Alwaysdata

El 30/11/2026 a las 21:18:38 de Bogotá quedó activo el release `backblaze-b2-01a22f02bdf28109`. Antes de activarlo, la API de Backblaze autenticó la clave estándar con HTTP `200` y confirmó el bucket, la región, el prefijo exacto `verificacion/` y las capacidades `readFiles`, `writeFiles` y `deleteFiles`. La prueba de Laravel subió un objeto sintético, leyó la misma versión y comparó su SHA-256. El borrado de esa versión devolvió `204` y la comprobación posterior de ausencia devolvió `404`.

Después del reinicio en Alwaysdata, `/up`, `/ready` y `/login` devolvieron `200` con TLS verificado. `/api/v1/me` sin token devolvió `401`, Scramble sin sesión devolvió `403` y `/.env` devolvió `404`. Se conservaron Sentry, Better Stack, la configuración de MariaDB y la purga de Sanctum. La clave B2 se guardó en el entorno privado del release y su caché tiene permisos `0600`. `B2_BACKUP_ENABLED=false` sigue vigente y el scheduler sigue sin una tarea de respaldos.

## Resend en Alwaysdata

Laravel ejecutó el comando existente `integraciones:verificar resend` con una clave **Sending access** de Resend Free. Se envió un único mensaje desde `onboarding@resend.dev` al correo de la cuenta. Resend aceptó el mensaje con el ID `01a22f72-bbad-7927-b1a4-694cc4c5fb04` y el estudiante confirmó su recepción en el buzón.

El release `resend-01a22f69cf9522ce` quedó activo el 30/11/2026 a las 21:37:28 de Bogotá. `/up`, `/ready` y `/login` devolvieron `200` con TLS verificado. La API protegida devolvió `401` sin token, Scramble devolvió `403` sin sesión y `/.env` devolvió `404`. Se comprobó que el transporte dedicado de Resend conserva el remitente de prueba y que el transporte predeterminado, Sentry, Better Stack y Backblaze mantienen su configuración. El scheduler conservó la purga de Sanctum y los respaldos siguieron deshabilitados.

## Auditoría final de Conocimiento

| Evidencia | Resultado |
|---|---|
| Anexo A, ejercicio 4 | El documento original `6.practica en clases (2).docx` y la asignación confirmada por el estudiante coinciden. `Producto` tiene nombre, marca, precio, stock y categoría. `Categoria` tiene nombre, descripción y tipo de mascota. `CatalogoTest` cubre la relación en ambos sentidos y la clave foránea. |
| Consultas y existencias del Anexo A | `ProductoOperacionesTest` cubre `tipo_mascota`, `marca`, `disponible`, sus combinaciones y enlaces de paginación. La actualización de existencias se verifica en `PATCH /api/v1/productos/{producto}/stock`, con casos de persistencia, permisos y validación. |
| PHPUnit para el Anexo A y los roles | `CatalogoTest`, `ProductoOperacionesTest` y `RolesTest` aprobaron 32 pruebas y 191 aserciones con MariaDB 11.8.9 recién migrada. El primer intento detectó datos sintéticos de una corrida incompleta de Insomnia. Se recreó exclusivamente el esquema aislado y se repitieron las tres clases. |
| Bruno CLI 4.4.0 | 40 de 40 peticiones y 41 de 41 casos de prueba aprobados en `Pruebas`. Se usó MariaDB 11.8.9 con TLS, un directorio de datos aislado y el esquema `tienda_mascotas_api_test` recién migrado para la auditoría. |
| Insomnia, Inso CLI 13.5.0 | 40 de 40 peticiones y 41 de 41 casos de prueba aprobados en el mismo entorno aislado. Inso requiere un archivo nativo para ejecutar desde CLI. Se convirtió una copia temporal del Postman v2.1 con los mismos métodos, rutas y códigos. La copia usó la API nativa de scripts para propagar variables, preparar el `429`, eliminar movimientos y cerrar ambos tokens. |
| API desde Bruno | Inicios de sesión y consultas, incluidos filtros y paginación, con `200`. Altas con `201`. Limpieza y cierre de ambos roles con `204`. Dog CEO y CATAAS devolvieron `200` en las consultas válidas y `404` en los casos inexistentes. El endpoint propio devolvió `200`. |
| Autenticación y errores controlados | `401` con token ausente o inválido, `403` al editar un producto como empleado, `404` para un producto inexistente y `422` por credenciales incorrectas. Una comprobación independiente dio cinco `422` seguidos por `429` en el sexto intento, con límite `5`, resto `0` y `Retry-After: 59`. |
| Salud HTTPS del sitio | `/up`, `/ready` y Breeze `/login` devolvieron `200`. La API protegida `/api/v1/me` devolvió `401` sin token. Scramble `/docs/api` devolvió `403` sin sesión. |
| Proveedores y Better Stack | En una petición HTTP por loopback, se simularon respuestas `503` de Dog CEO y CATAAS dentro del proceso aislado. El endpoint de Laravel devolvió `503` y registró dos avisos locales. Better Stack aceptó `api.request` con `202`. El estudiante vio el evento `GET api/v1/recursos-mascotas` con estado `503` el 30/11/2026 a las 22:39:17 de Bogotá. |
| Error HTTP de la API y Sentry | Una segunda petición por loopback causó una `RuntimeException` sintética dentro del controlador y devolvió `500`. El estudiante encontró el evento `959ae87711294ae096c06e33d9793f52` en Sentry con entorno `production`, nivel `error` y tipo `RuntimeException`. La prueba usó el código y la telemetría del release `resend-01a22f69cf9522ce`, desde un proceso temporal con la conexión de base de datos inhabilitada. El sitio público y el release activo se conservaron. |
| Límites de peticiones al inicio de la auditoría | El login aplicaba 5 solicitudes por minuto por ruta e IP. Perfil, alias y logout tenían 60 por minuto. Recursos externos tenía 30 por minuto. El grupo de catálogos, inventario y resumen quedó cubierto en el [despliegue del límite general](#límite-general-de-peticiones). |
| Release y scheduler | Alwaysdata mantuvo activo `resend-01a22f69cf9522ce`. `schedule:list` confirmó `sanctum:prune-expired --hours=24`. Se comprobó por SSH que la sonda de telemetría ya se había retirado. |

Las corridas válidas de Bruno, Insomnia y PHPUnit quedaron registradas antes de la interrupción. La instancia de MariaDB, los servidores de prueba y los directorios temporales de la auditoría se retiraron al terminar. La [guía de integraciones](INTEGRACIONES.md) enlaza las evidencias de producción.

## Límite general de peticiones

El instrumento exige que el login tenga un umbral más estricto y deja abierta la cifra del límite general. Se reutilizó el umbral de 60 solicitudes por minuto por usuario ya utilizado en la API. Categorías, productos, movimientos y resumen comparten una misma cuota. Los límites de sesión, recursos externos y login se conservan separados. El login mantiene 5 por minuto por IP.

En PHP 8.3.27 y MariaDB 11.8.9 aislada con TLS aprobaron tres pruebas de Rate Limiting con 284 aserciones y una prueba del contrato Scramble con 520 aserciones. Las primeras 60 consultas alternadas entre los cuatro módulos devolvieron `200`. Al agotar la cuota, cada módulo devolvió `429` en JSON con `Retry-After`. Un segundo token del mismo usuario compartió la cuota. Otra cuenta y la ruta de sesión conservaron sus límites, y la ventana se restableció al transcurrir el minuto. El login siguió devolviendo `429` en el sexto intento. El contrato exportado agregó `429` a las 20 operaciones afectadas.

En Alwaysdata se activó definitivamente `rate-limit-f54652e7120d02fe` el 01/12/2026 a las 07:39:13 de Bogotá. La primera ventana provisional venció y revirtió al release anterior. Se reactivó el mismo candidato y se verificó después del reinicio de FastCGI.

| Comprobación HTTPS | Resultado |
|---|---|
| 60 consultas alternadas con el usuario de evaluación empleado | 60 respuestas `200`. `X-RateLimit-Limit` fue `60` y el contador descendió hasta `0`. |
| Categorías, productos, movimientos y resumen con cuota agotada | `429` en JSON en los cuatro módulos, con `Retry-After` de 25, 24, 23 y 23 segundos respectivamente. |
| Sesión y disponibilidad | `/api/v1/me`, `/up` y `/ready` devolvieron `200`. Se revocó el token temporal. |
| Alcance del despliegue y reversión | Se modificó el archivo de rutas y se regeneró su caché. El candidato reutiliza entorno, almacenamiento, configuración y dependencias del release anterior, incluido el scheduler. `resend-01a22f69cf9522ce` se conserva para reversión. |
