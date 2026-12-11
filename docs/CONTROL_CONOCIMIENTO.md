# Matriz del instrumento de Conocimiento

Fuente: instrumento original **Conocimiento — Fundamentos de Aplicaciones Móviles**, del docente James Mosquera Rentería, archivo `1.Conocimiento (2).docx`. Las filas obligatorias agrupan las cláusulas del instrumento y sus entregables. Solo las filas **Verificado** cuentan para el indicador interno. El instrumento no asigna pesos ni porcentajes. La última sección recoge mejoras fuera del cálculo.

**Cierre de la verificación.** El README reúne el video y la presentación final. El control registra 22 de 23 grupos verificados y uno parcial por la entrega privada de accesos. El [cierre de Desempeño](../mobile/docs/ENTREGA_DESEMPENO.md) reúne las evidencias de la aplicación Flet publicada. Las credenciales de evaluación están disponibles para entregarlas al docente de forma privada en Q10. La auditoría repitió la suite Laravel en su base aislada, con 118 pruebas aprobadas, una omitida y 2.450 aserciones. Producción respondió por HTTPS con `200` en `/ready`, `401` en `/api/v1/me` y `403` en Scramble sin autorización.

## Cierre del incidente de acceso

El 6 de diciembre de 2026 se cambió la contraseña de la cuenta administradora de evaluación en producción mediante el hash de Laravel. Se invalidaron sus sesiones web, accesos recordados y tokens de Sanctum. La sesión y el acceso recordado anteriores redirigieron al formulario de ingreso. El token anterior recibió `401` y la contraseña anterior fue rechazada por Breeze y por el servicio de autenticación de Flet.

La contraseña nueva funcionó en ambos flujos. Se cerró la sesión web de verificación y se revocó el token temporal de Flet. La cuenta quedó con cero sesiones web y cero tokens de Sanctum activos. La entrega del acceso actualizado al docente sigue pendiente por el canal privado indicado en Q10.

## Requisitos obligatorios

| Requisito | Estado | Evidencia | Acción para cerrar |
|---|---|---|---|
| Escenario asignado del Anexo A | Verificado | Ejercicio 4, Tienda de mascotas, en el documento original `6.practica en clases (2).docx`. Los modelos y la relación 1:N, los filtros de catálogo y la actualización de existencias se contrastaron con el código y las pruebas existentes. [Detalle](RESULTADOS_PRUEBAS.md#auditoría-final-de-conocimiento). | — |
| Explorar dos APIs públicas y documentar sus peticiones | Verificado | Dog CEO y CATAAS, con casos válidos y de error en [bruno/v1/apis-publicas](../bruno/v1/apis-publicas) y [README](../README.md). | — |
| Integrar una API externa útil mediante Laravel | Verificado | `RecursosMascotas` utiliza el cliente HTTP, tiempos de espera, reintentos y caché. Laravel expone los recursos en un endpoint propio. | — |
| Respuesta controlada y registro visible cuando falle un proveedor | Verificado | Una petición HTTP interna al release de Alwaysdata, con fallo simulado de ambos proveedores, devolvió `503` y produjo dos avisos locales. Better Stack aceptó `api.request` con HTTP `202`. El estudiante confirmó `GET api/v1/recursos-mascotas` con estado `503` el 30/11/2026 a las 22:39:17 de Bogotá. | Mostrar la evidencia en el video. |
| Estructura REST versionada y separación entre web y API | Verificado | `routes/api.php`, controladores `Api/V1`, Form Requests, API Resources y policies en el repositorio. | — |
| CRUD de entidad principal, clasificación y regla especial | Verificado | Productos, categorías y movimientos tienen listado, detalle, creación, actualización y eliminación. El contrato contiene 26 operaciones. | — |
| Paginación, filtros, resumen y endpoint de recursos externos | Verificado | Consultas cubiertas con datos de base aislada y pruebas de humo del API desplegado. [Resultados](RESULTADOS_PRUEBAS.md). | Mostrar filtros y paginación con datos en el video. |
| Breeze, usuarios compartidos y ciclo de autenticación con Sanctum | Verificado | Login con `email`, `password` y `device_name`, perfil y rol en `/me`, expiración configurada y revocación de la sesión API comprobada. Las rutas v1 distintas de login exigen Sanctum. | — |
| Purga de tokens expirados | Verificado | Tarea 40558 en Alwaysdata y `sanctum:prune-expired --hours=24` en el scheduler. [Resultados](RESULTADOS_PRUEBAS.md). | — |
| Autorización, validación, códigos JSON y protección de campos | Verificado | Policies para ambos roles, Form Requests y API Resources. Bruno y PHPUnit cubren `401`, `403`, `404`, `422` y `429`. | — |
| Límite general de la API con un umbral más estricto para login | Verificado | Categorías, productos, movimientos y resumen comparten 60 solicitudes por minuto por usuario. Alwaysdata devolvió `200` a las primeras 60 y `429` en JSON con `Retry-After` en los cuatro módulos. El login conserva 5 por minuto por IP, verificado en PHPUnit. Scramble documenta los nuevos `429`. [Pruebas del límite](RESULTADOS_PRUEBAS.md#límite-general-de-peticiones). | — |
| API en producción con HTTPS y `APP_DEBUG=false` | Verificado | Humo HTTPS y configuración de producción comprobados en Alwaysdata. El estudiante confirmó manualmente el inicio de sesión de administrador y empleado en producción. | — |
| Scramble con el gate y autenticación Bearer documentada | Verificado | El estudiante confirmó manualmente que el administrador accede a Scramble y que el empleado recibe `403 Forbidden` en producción. OpenAPI JSON requiere sesión web de administrador. [Resultados](RESULTADOS_PRUEBAS.md). | — |
| Bruno en el repositorio con entornos local y producción | Verificado | Colección, carpeta de APIs públicas, tokens por variable y entornos `Local`, `Producción` y `Pruebas`. Bruno CLI 4.4.0 aprobó 40 peticiones y 41 casos de prueba en la auditoría final. | — |
| Ejecutar las mismas peticiones en Insomnia | Verificado | Inso CLI 13.5.0 ejecutó las mismas 40 peticiones de la colección exportada y aprobó 41 casos de prueba. La prueba usó una copia temporal en formato Insomnia y la base aislada. [Detalle](RESULTADOS_PRUEBAS.md#auditoría-final-de-conocimiento). | — |
| Registros de la API en Better Stack | Verificado | Solicitud real registrada, HTTP `202` de ingestión y eventos confirmados en Live Tail. | — |
| Sentry operativo y evidencia de un error originado en la API | Verificado | Una petición HTTP interna a la API del release de Alwaysdata devolvió `500` por una excepción controlada. El estudiante confirmó el evento `959ae87711294ae096c06e33d9793f52`, entorno `production`, nivel `error` y tipo `RuntimeException`. | Mostrar el evento en el video. |
| Backblaze B2 en producción | Verificado | Alwaysdata confirmó el bucket privado, el prefijo `verificacion/` y los permisos efectivos `readFiles`, `writeFiles` y `deleteFiles`. Laravel subió el objeto sintético, confirmó su SHA-256 al leerlo y eliminó su versión exacta. Release `backblaze-b2-01a22f02bdf28109` activo y sitio saludable. [Resultados](RESULTADOS_PRUEBAS.md). | — |
| Resend en producción | Verificado | Laravel envió un correo controlado desde Alwaysdata con Resend Free. El estudiante confirmó la recepción en su buzón. Release `resend-01a22f69cf9522ce` activo. [Resultados](RESULTADOS_PRUEBAS.md). | — |
| Repositorio GitHub, README, commits en español y enlace de entrega | Verificado | Rama `main` disponible en el [repositorio público](https://github.com/SANTIBETA777/tienda-mascotas). El docente puede consultar el historial, la sección [API del README](../README.md) y las colecciones sin invitación. La revisión previa comprobó los archivos y las plantillas. | Compartir el enlace. |
| Entregar URL de API, Scramble y acceso de evaluación por rol | Parcial | URLs en la [ficha de entrega](ENTREGA_CONOCIMIENTO.md), accesos de ambos roles comprobados y credenciales listas para el docente. | Entregar las credenciales de evaluación de forma privada en Q10. |
| Video explicativo y enlace | Verificado | El estudiante confirmó la grabación. El enlace de Vidyard figura en el README y respondió `200` en el cierre documental. [Video explicativo](https://share.vidyard.com/watch/ybs5cAscMpEGZ7MCZbjYkA) | — |
| Presentación y enlace | Verificado | Archivo final en `docs/` incorporado a la ficha y al README. [Descargar presentación final](Tienda_Mascotas_Presentacion_Final.pptx?raw=true) | — |

## Mejoras opcionales

Estas mejoras se conservan cuando existen y quedan fuera del cálculo académico.

| Mejora | Estado actual |
|---|---|
| Cifrado y restauración de respaldos B2, custodia de la identidad y copias externas | Recuperación sintética ya verificada. La custodia de la identidad se conserva. |
| Respaldos de datos reales, usuario de exportación MariaDB y programación automática | Respaldos deshabilitados. Ninguna de estas acciones es necesaria para cerrar B2 en este instrumento. |
| Creación de claves administrativas, uso o rotación de la clave maestra | Procedimiento cancelado. La prueba académica reutiliza una clave estándar emitida en el panel. |
| Heartbeat adicional de Better Stack, controles de recuperación y verificación ampliada de infraestructura | Las pruebas ya realizadas permanecen en [resultados](RESULTADOS_PRUEBAS.md). |
