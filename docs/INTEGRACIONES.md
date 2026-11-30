# Integraciones y comprobación de extremo a extremo

El código queda disponible para el entorno autorizado. Usa variables privadas del host, sin llevar valores al repositorio. Las pruebas locales de la API no acreditan entrega remota.

| Servicio | Configuración | Prueba autorizada |
|---|---|---|
| Sentry | `SENTRY_LARAVEL_DSN`. Se transmite un evento reducido a identificador, severidad, mensaje genérico y tipo de error. | `php artisan integraciones:verificar sentry --no-interaction`. Localiza el evento controlado en el panel y verifica que la carga esté limpia de URL, cuerpo, usuario, cabeceras y argumentos. |
| Better Stack | `BETTER_STACK_LOGS_URL` y `BETTER_STACK_SOURCE_TOKEN`. La API envía método, patrón de ruta, estado y fecha. `BETTER_STACK_HEARTBEAT_URL` es opcional. | `php artisan integraciones:verificar better-stack --no-interaction`. Confirma la entrada y luego busca `api.request` tras consultar un recurso. Configura monitores HTTPS para `/up` y `/ready`. El heartbeat se envía tras una purga exitosa. |
| Backblaze B2 | Bucket privado, clave acotada, `AWS_BUCKET`, `AWS_DEFAULT_REGION`, `AWS_ENDPOINT`, `AWS_ACCESS_KEY_ID` y `AWS_SECRET_ACCESS_KEY`. | `php artisan integraciones:verificar b2 --no-interaction`. Crea un objeto temporal, compara el contenido, lo elimina y confirma su ausencia. Para respaldos, usa una ruta privada, sube el dump por S3 y prueba la restauración con la guía de despliegue. |
| Resend | `MAIL_MAILER=resend`, `RESEND_API_KEY`, `MAIL_FROM_ADDRESS` y `MAIL_FROM_NAME`. Verifica el dominio remitente y DNS. | `php artisan integraciones:verificar resend --destinatario=<correo-autorizado> --no-interaction`. Confirma aceptación en Resend y recepción en el buzón. |

Los errores de envío de registro o heartbeat producen un mensaje local genérico. `/ready` usa una consulta SQL mínima y devuelve solo `ready` o `unavailable`.

- [Sentry para Laravel](https://docs.sentry.io/platforms/php/guides/laravel/)
- [Ingestión HTTP de Better Stack](https://betterstack.com/docs/logs/ingesting-data/http/logs/)
- [Claves compatibles con S3 de Backblaze](https://www.backblaze.com/docs/cloud-storage-s3-compatible-app-keys)
- [Correo de Laravel y Resend](https://laravel.com/docs/13.x/mail#resend-driver)
