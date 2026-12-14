# Entrega de Producto — Tienda de Mascotas

Instrumento de Fundamentos de Aplicaciones Móviles. Entrega académica del 14 de diciembre de 2026.

## Enlaces de entrega

| Recurso | Ubicación |
|---|---|
| Repositorio y código fuente | [Repositorio GitHub](https://github.com/SANTIBETA777/tienda-mascotas) · [Laravel](../app/) · [Flet](../mobile/) |
| Aplicación web | [Tienda de Mascotas](https://tienda-mascotas-santibeta.alwaysdata.net/) |
| APK Android 1.0.0 | [GitHub Release](https://github.com/SANTIBETA777/tienda-mascotas/releases/tag/v1.0.0) · [Descarga directa](https://github.com/SANTIBETA777/tienda-mascotas/releases/download/v1.0.0/tienda-mascotas.apk) · [Instalación](../README.md#instalar-tienda-de-mascotas-en-android) |
| API REST v1 | [URL base](https://tienda-mascotas-santibeta.alwaysdata.net/api/v1) · [Scramble](https://tienda-mascotas-santibeta.alwaysdata.net/docs/api) |
| API REST v2 | [URL base](https://tienda-mascotas-santibeta.alwaysdata.net/api/v2) · [Scramble](https://tienda-mascotas-santibeta.alwaysdata.net/docs/api/v2) |
| Colección de Bruno | [Carpetas de API v1 y v2](../bruno/) · [Autenticación y endpoints](../README.md#api) |
| Video final | [Ver Producto en Vidyard](https://share.vidyard.com/watch/fSh36woivzsrb28xAS7DAn) |
| Presentación complementaria | [Ver en GitHub](https://github.com/SANTIBETA777/tienda-mascotas/blob/main/docs/Presentacion_Producto_Final.pptx) · [Descargar PowerPoint](https://github.com/SANTIBETA777/tienda-mascotas/raw/main/docs/Presentacion_Producto_Final.pptx) |
| Evidencia y operación | [Matriz de Producto](MATRIZ_PRODUCTO.md) · [Documentación móvil](../mobile/README.md) · [Resultados de pruebas](RESULTADOS_PRUEBAS.md) · [Monitoreo e integraciones](INTEGRACIONES.md) |

Esta presentación es un material complementario elaborado voluntariamente por el estudiante. Aunque el instrumento de evaluación Producto no exige una presentación en PowerPoint, se incluye para facilitar la comprensión de la arquitectura, las funcionalidades y el funcionamiento de la aplicación desarrollada.

Los endpoints protegidos de v1 y v2 requieren un token Bearer de Sanctum. Scramble y OpenAPI JSON requieren una sesión web de administrador. El APK utiliza la API de producción por HTTPS.

## Alcance comprobado

- Laravel centraliza los datos y aplica los permisos de administrador y empleado. La web y el APK comparten catálogo, inventario e historial. La prueba en producción del release web `43b568c` comprobó ambos sentidos con un producto temporal y verificó luego su eliminación.
- El APK conserva copias de lectura en SQLite, muestra la última sincronización y refresca la copia al reconectar. Crear o editar sin conexión mediante una cola de operaciones pendientes quedó fuera del alcance opcional. [Flujo móvil](../mobile/README.md)
- Tras un `401` por vencimiento, el usuario puede iniciar sesión y recuperar su contexto. El cierre de sesión revoca el token actual y retira la copia local de esa cuenta. Android genera Excel y PDF filtrados. La interfaz web también ofrece ambos formatos.
- El catálogo v1 usa `links` y `meta`. El endpoint v2 usa `paginacion`. La aplicación Android mantiene su integración con v1. La matriz registra el error móvil correlacionado entre Sentry y Better Stack y las comprobaciones de salud.
- El estudiante confirmó que instaló el APK en dos dispositivos Android y que grabó y publicó el video de Producto. La matriz distingue esas confirmaciones de la evidencia audiovisual que se haya podido revisar.

## Entrega privada y revisión

Los enlaces quedan listos para Q10. La publicación del envío en Q10, la entrega privada de las dos cuentas al profesor y la disponibilidad de la API durante la revisión quedan pendientes de confirmación. Comparte las credenciales de administrador y empleado exclusivamente por el canal privado.
