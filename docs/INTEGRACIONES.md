# Integraciones y comprobación de extremo a extremo

El código queda disponible para el entorno autorizado. Usa variables privadas del host, sin llevar valores al repositorio. Las pruebas locales de la API no acreditan entrega remota.

| Servicio | Configuración | Prueba autorizada |
|---|---|---|
| Sentry | `SENTRY_LARAVEL_DSN` privado, `SENTRY_RELEASE` con el SHA completo del release y `zend.exception_ignore_args=On`. Solo captura excepciones en producción. | Usa el comando de verificación de la aplicación y confirma su ID en el panel. |
| Better Stack | `BETTER_STACK_LOGS_URL` y `BETTER_STACK_SOURCE_TOKEN` en el entorno privado. Canal Monolog dedicado con respaldo local. | Ejecuta la señal controlada y verifica un evento `api.request` real en Live Tail después del despliegue autorizado. |
| Backblaze B2 | Disco `backblaze` con adaptador S3, bucket privado y variables `B2_*`. | `php artisan integraciones:verificar b2 --no-interaction`. Comprueba contenido por SHA-256, elimina la versión exacta y verifica su ausencia. |
| Resend | `RESEND_API_KEY` privada con **Sending access** y `RESEND_FROM_ADDRESS` para el transporte dedicado. La prueba gratuita usa `onboarding@resend.dev` y el correo de la cuenta. | `integraciones:verificar resend` envía un único mensaje controlado. Confirma la aceptación en Resend y la entrega. |

Los errores de envío de registro o heartbeat producen un mensaje local genérico. `/ready` usa una consulta SQL mínima y devuelve solo `ready` o `unavailable`.

## Sentry en Alwaysdata

Laravel registra las excepciones mediante `Integration::handles`. El filtro crea un evento con ID, fecha, severidad, mensaje genérico, entorno, SHA del release y clase de excepción. Sentry agrupa los eventos por clase. El filtro descarta el mensaje original, la traza, los argumentos, las cabeceras, cookies, cuerpos, URL y datos del usuario. Se desactivaron PII, trazas, perfiles, métricas, registros de Sentry, breadcrumbs y los reportes del cliente. El transporte verifica TLS y limita a dos segundos el tiempo de espera HTTP.

El 30 de noviembre de 2026 se activó el release `d7b566023eca2480b4308f24b1353ac58cc37368`. El identificador se calculó sobre el commit base `7396a30` y las huellas de los tres archivos de ejecución de Sentry. La versión conserva el mismo almacenamiento y todos los valores del entorno anterior, salvo las dos variables de Sentry añadidas al archivo privado del candidato.

Sentry respondió HTTP `200` a la excepción controlada `7ea792cc4e72402fb3ceb7b666fb91c6`. Se confirmó en el panel de `tienda-mascotas-api` el entorno `production` y el release esperado. La comprobación en el transporte verificó el mensaje genérico, la clase `RuntimeException` y la ausencia de datos de solicitud, usuario, contextos, trazas, argumentos y breadcrumbs.

1. Tras la autorización, prepara un release nuevo al lado del que está activo y registra su identificador. Usa el SHA completo del commit o la huella de contenido de un candidato autorizado para desplegarse sin commit. Reutiliza los locks y compila Vite como en la guía de despliegue. Copia el entorno privado para la versión candidata con permisos `0600`, conservando `APP_KEY`, acceso a MariaDB y las demás variables. Introduce el DSN mediante el formulario gráfico de entrada oculta que lo transmite por SSH. Guarda el identificador en `SENTRY_RELEASE`. Las cuentas y los datos de la base se conservan con el mismo destino SQL.
2. En Alwaysdata, establece `zend.exception_ignore_args=On` en **Environment → PHP** y verifica su valor efectivo para PHP web y CLI antes de activar el DSN. El valor se puede comprobar en CLI con `php -i | grep '^zend.exception_ignore_args'`. Verifica el valor web por el panel o mediante un proceso privado del mismo SAPI. Si la protección está apagada, el filtro descarta los eventos. Mantén `APP_ENV=production` y `APP_DEBUG=false`. Genera la caché de la versión candidata con `php artisan optimize --no-interaction` y protege `bootstrap/cache/config.php` con `chmod 600`.
3. Guarda el destino actual del enlace `current` y activa la versión candidata. Comprueba `/up`, `/ready`, login y logout de Sanctum para ambos roles, catálogo, resumen, recursos, sesión de Breeze y Scramble del administrador. Revisa la próxima purga de Sanctum con `php artisan schedule:list --no-interaction` y la recurrencia en los registros de Alwaysdata.
4. Emite una sola excepción sintética desde el directorio activo. Usa el ID que imprime el comando para verificar en el panel de `tienda-mascotas-api` el entorno `production`, el SHA de la versión y la ausencia de información sensible. La salida del comando por sí sola no demuestra recepción.

```sh
php -d zend.exception_ignore_args=1 artisan integraciones:verificar sentry --no-interaction
```

El SDK también registra `sentry:test`. Usa el comando oficial como diagnóstico de conectividad en una copia aislada con un DSN suministrado mediante el entorno privado. El SDK 4.31.0 construye un cliente propio y omite el filtro de Laravel para ese diagnóstico. El comando `integraciones:verificar sentry` ejercita el filtro real desde Artisan. [Implementación del comando oficial](https://github.com/getsentry/sentry-laravel/blob/4.31.0/src/Sentry/Laravel/Console/TestCommand.php)

Para la evidencia académica se envió una solicitud HTTP interna a `GET /api/v1/recursos-mascotas` en Alwaysdata. Una `RuntimeException` sintética produjo HTTP `500` y el evento `959ae87711294ae096c06e33d9793f52`. El estudiante confirmó en el panel el ID, el entorno `production`, el nivel `error` y el tipo de excepción. La sonda temporal ya fue retirada. [Resultados de la auditoría](RESULTADOS_PRUEBAS.md#auditoría-final-de-conocimiento)

```bash
set -o pipefail
php -d zend.exception_ignore_args=1 artisan sentry:test --no-interaction --no-ansi 2>&1 |
  grep -E '^Test event sent with ID: [[:xdigit:]]{32}$'
```

Guarda la ruta anterior con `readlink -f current`. Para activar o revertir, crea un enlace temporal a la ruta elegida en el mismo directorio que `current` y reemplaza el enlace con `mv -Tf`. Después de una reversión, comprueba `/up`, `/ready` y el scheduler. Cada versión conserva su entorno privado. Para desactivar solo Sentry, retira el DSN del entorno de la versión activa, vuelve a generar la caché y reaplica sus permisos `0600`.

## Backblaze B2 y respaldos de MariaDB

El disco dedicado usa `B2_KEY_ID`, `B2_APPLICATION_KEY`, `B2_BUCKET`, `B2_REGION` y `B2_ENDPOINT`. El host debe ser el endpoint S3 regional HTTPS de Backblaze. El disco predeterminado de Laravel sigue siendo `local`. Mantén el bucket privado, con SSE-B2 y sin CORS para esta integración de servidor a servidor.

- Usa una clave temporal de lectura y escritura limitada a `verificacion/` para la prueba remota. Comprueba que permita borrar una versión específica. El comando solo elimina la versión que acaba de crear. Una escritura que quede indeterminada por un fallo de transporte requiere revisión del prefijo en el panel. Configura un ciclo de vida corto para los objetos temporales.
- Usa una clave de solo escritura limitada a `respaldos/` para los respaldos y una clave temporal de solo lectura para las recuperaciones. Limita ambas al bucket. Conserva los límites de uso en el panel y comprueba el egreso disponible antes de descargar un respaldo.
- Entrega las credenciales por entrada privada durante el despliegue autorizado. Almacénalas en el entorno del release fuera de la raíz web y protege el archivo y la caché de configuración con modo `0600`. Reserva la clave privada de recuperación para el equipo del custodio.

La [guía de despliegue](DESPLIEGUE.md) contiene la exportación, el procedimiento de recuperación y el criterio para verificar la restauración.

### Validación real con datos sintéticos

Prepara `synthetic.sql.gz.age` en una carpeta temporal privada a partir de una instancia MariaDB desechable. En Windows, ejecuta `deploy/Backblaze-Verification.ps1` con PowerShell en modo STA y los parámetros `-Workspace`, `-Bucket` y `-Region`. La ventana recibe las dos credenciales en campos ocultos. Las transmite por entrada estándar a `deploy/backblaze-verify.php`, que carga el disco dedicado de Laravel con configuración aislada. La salida conserva únicamente la evidencia técnica. El formulario no guarda las credenciales en el entorno ni en archivos.

La prueba opera solo bajo `verificacion/`: sube, lee una versión específica, compara SHA-256 y verifica el acceso anónimo, TLS y SSE-B2. Después borra cada versión exacta y comprueba que el nombre no tenga versiones ni marcadores de eliminación. La copia recuperada se conserva temporalmente para verificar su SHA-256, descifrar y restaurar en el segundo esquema aislado. Mantén `B2_BACKUP_ENABLED=false`.

La transferencia, el borrado y la recuperación sintética se verificaron en el bucket real el 30/11/2026. El estudiante confirmó en el panel el ciclo de vida de `respaldos/`: 28 días hasta ocultar y un día adicional hasta eliminar. Esa regla pertenece al prefijo operativo. Los objetos de `verificacion/` se eliminaron por versión durante la prueba. Consulta los códigos y la evidencia de restauración en [RESULTADOS_PRUEBAS.md](RESULTADOS_PRUEBAS.md).

## Better Stack en Alwaysdata

El canal predeterminado de Laravel conserva su configuración. El middleware terminable de la API usa el canal Monolog `better_stack`. Su manejador conserva únicamente `dt`, `message`, `method`, `route` y `status`. La ruta se coteja con las plantillas de Laravel. El evento de prueba admite solo fecha y mensaje fijo. La copia se guarda primero en `storage/logs/api-operational-AAAA-MM-DD.log` con permisos `0600` y rotación de tres archivos.

El contador de archivos protege el almacenamiento y el cupo remoto con un máximo de 600 eventos admitidos por hora UTC. Los eventos descartados por el límite no se guardan ni se envían. El envío usa HTTPS verificado, un destino de ingestión de Better Stack, un segundo para conectar y dos segundos en total. Las redirecciones están desactivadas. Solo HTTP `202` confirma la ingestión. Los fallos del proveedor conservan el respaldo local de los eventos admitidos y la respuesta de la API.

### Preparación y reversión

1. Tras autorizar el despliegue, prepara un release `better-stack-<huella de 40 caracteres>` al lado del release de Sentry activo. Parte de una copia del release validado, aplica los archivos revisados y conserva dependencias, artefactos Vite y almacenamiento compartido. Regenera el autoload con `composer dump-autoload --no-dev --optimize --no-interaction`. Excluye la caché de configuración del release base y crea un enlace `.env` en el candidato hacia `shared/.env.<nombre-del-release>`. Conserva el destino actual de `current`.
2. Ejecuta `deploy/BetterStack-Token.ps1` con Windows PowerShell en modo STA y el parámetro `-Candidate`. La ventana acepta el Source Token en un campo oculto y lo transmite por entrada estándar a través de SSH con huella fijada. El servidor copia el entorno de Sentry al candidato y solo cambia `BETTER_STACK_LOGS_URL` y `BETTER_STACK_SOURCE_TOKEN`. Verifica que el archivo privado tiene permisos `0600`. La ventana confirma el guardado sin cambiar `current`.
3. Con la configuración del candidato, genera la caché de Laravel y protégela con permisos `0600`. Comprueba las variables mediante presencia o ausencia, sin mostrar sus valores. El despliegue no requiere migraciones. Activa el candidato mediante un reemplazo atómico del enlace `current`.
4. Comprueba `/up`, `/ready`, la API con ambos roles, Breeze, Scramble y el scheduler. En la primera validación de una fuente nueva, ejecuta `php artisan integraciones:verificar better-stack --no-interaction` y busca `integracion.academica` en Live Tail. Si esa señal ya está verificada, conserva la evidencia. Consulta un recurso real y comprueba el evento `api.request` y su copia local. Conserva evidencia con los campos permitidos. El monitor existente de `/up` puede acompañarse de otro para `/ready`. El heartbeat conserva su comportamiento diario y solo se activa si se configura su URL.
5. Si falla una comprobación crítica, vuelve a apuntar `current` al release de Sentry y repite las comprobaciones HTTPS y del scheduler. La copia separada del entorno evita que el token nuevo se use en la versión anterior.

Al mover `current` en Alwaysdata, abre una ventana provisional con reversión automática y coordina **Web → Sites → Restart**. Espera la confirmación del panel. Comprueba en PHP FastCGI la ruta física del front controller y del bootstrap antes de probar la API. En este despliegue, Apache sirvió archivos nuevos mientras FastCGI conservaba entradas del release anterior en OPcache. La renovación de FastCGI restableció la correspondencia con el enlace y mantuvo las directivas de caché y seguridad. Si reviertes después de reiniciar, comprueba también qué versión carga PHP y coordina otro reinicio si conserva el candidato. [Reinicio de sitios en Alwaysdata](https://help.alwaysdata.com/en/docs/web-hosting/sites/restart-a-site/) · [Configuración de OPcache](https://www.php.net/manual/en/opcache.configuration.php)

El 30/11/2026 quedó activo el release `better-stack-3af7419910a2130fcfe537a387d7a31712877792`. Quedaron verificados la señal controlada, el respaldo local de una solicitud real, HTTP `202` para `api.request` desde FastCGI y ambos eventos de API en Live Tail. El release de Sentry queda disponible para reversión. Consulta las horas y los controles por módulo en [RESULTADOS_PRUEBAS.md](RESULTADOS_PRUEBAS.md).

En la auditoría final se simularon fallos de Dog CEO y CATAAS en una solicitud HTTP interna. Laravel devolvió `503` y Better Stack aceptó el registro con HTTP `202`. El estudiante confirmó el evento `api.request` de `GET api/v1/recursos-mascotas`, con estado `503`, el 30/11/2026 a las 22:39:17 de Bogotá. [Resultados de la auditoría](RESULTADOS_PRUEBAS.md#auditoría-final-de-conocimiento)

En una sesión de Windows PowerShell en modo STA, carga el formulario como UTF-8. Usa `-SelfTest` para la comprobación local con datos ficticios. Para introducir el token tras autorizar el despliegue, usa `-Candidate` con el nombre del release preparado.

```powershell
$formulario = [scriptblock]::Create([IO.File]::ReadAllText((Resolve-Path 'deploy/BetterStack-Token.ps1').Path))
& $formulario -Candidate 'better-stack-<huella-de-40-caracteres>'
```

## Estado de Backblaze y Resend en producción

Backblaze B2 quedó verificado con la escritura, lectura, validación SHA-256 y eliminación de una versión exacta de un objeto sintético. La comprobación final de ausencia devolvió `404`. Los respaldos automáticos siguen deshabilitados. [Evidencia de Backblaze](RESULTADOS_PRUEBAS.md#backblaze-b2-en-alwaysdata)

Resend Free quedó verificado con un correo enviado desde Laravel en Alwaysdata. Resend aceptó el mensaje `01a22f72-bbad-7927-b1a4-694cc4c5fb04` y el estudiante confirmó la recepción. [Evidencia de Resend](RESULTADOS_PRUEBAS.md#resend-en-alwaysdata)

## Referencias

- [Sentry para Laravel](https://docs.sentry.io/platforms/php/guides/laravel/)
- [Ingestión HTTP de Better Stack](https://betterstack.com/docs/logs/ingesting-data/http/logs/)
- [Claves compatibles con S3 de Backblaze](https://www.backblaze.com/docs/cloud-storage-s3-compatible-app-keys)
- [Correo de Laravel y Resend](https://laravel.com/docs/13.x/mail#resend-driver)
