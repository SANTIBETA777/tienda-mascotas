# Pruebas de clientes y proveedores

## Bruno

- Abre `bruno/` y selecciona **Pruebas**. **API v1** conserva las 40 peticiones originales. **API v2** puede ejecutarse por separado y usa el login de v1 para probar ambos roles, comparar las respuestas y revocar los tokens temporales. El router se inicia con `php -S 127.0.0.1:8010 -t public tests/Support/bruno-server.php`. Verifica el esquema `tienda_mascotas_api_test` y la colección comprueba esa respuesta antes del login. Guarda las contraseñas únicamente como secretos locales de Bruno.
- Usa `bruno-humo/` aparte. Sus ocho solicitudes leen datos y crean y revocan un token de prueba. En producción configura un origen HTTPS real. Repite con cada rol y su valor `rol_esperado`. El entorno Pruebas de humo usa un servidor normal de Laravel en puerto 8011 con la base de pruebas, separado del router de las 40 peticiones.

## Insomnia

Importa [TiendaMascotas.postman_collection.json](../insomnia/TiendaMascotas.postman_collection.json) como colección Postman v2.1. Incluye los 40 métodos, URL, cuerpos, autenticación variable y expectativas HTTP. Configura las claves como secretos locales. Antes de enviar peticiones, comprueba que `GET http://127.0.0.1:8010/__bruno/ready` indique `tienda_mascotas_api_test`.

Comprueba en el importador que se conservaron los scripts de status y captura de variables. Si el cliente omite scripts, completa a mano el identificador de corrida con 16 a 40 caracteres alfanuméricos en minúscula, las fechas de filtro, correo y contraseña temporales, los Bearer y los ID devueltos por las altas. El bloque 429 y la limpieza auxiliar conservan estos pasos manuales:

- Tras los logins y el caso de credenciales incorrectas, repite la solicitud de preparación hasta que `X-RateLimit-Remaining` indique 0. Ejecuta la siguiente dentro de la ventana y comprueba `429` y `Retry-After`.
- Tras borrar la salida, lista los movimientos del producto de prueba y elimina los restantes en orden descendente de ID antes del producto y la categoría. Usa el token administrador.
- Revoca también el token administrador con `POST /api/v1/logout`. Ambos cierres devuelven `204`.

La auditoría final verificó las 40 peticiones y 41 casos de prueba con Inso CLI 13.5.0. Para ejecutarlas en la terminal se usó una copia temporal en formato Insomnia con sus scripts nativos. La colección Postman permanece disponible para la importación gráfica y conserva los pasos auxiliares descritos arriba. [Resultados](RESULTADOS_PRUEBAS.md#auditoría-final-de-conocimiento).

## Contratos de proveedores

| Proveedor | URL base y versión | Petición comprobable | Encabezados y resultado esperado |
|---|---|---|---|
| Dog CEO | `https://dog.ceo/api`, sin prefijo de versión en las rutas usadas | `GET /breeds/list/all` y `GET /breed/raza-inexistente-987654/images/random` | `Accept: application/json`. `200` con `message` como mapa de razas y subrazas, y `status: success`. La raza inexistente devuelve `404` con `status: error`. |
| CATAAS | `https://cataas.com`, sin prefijo de versión en las rutas usadas | `GET /cat?json=true` y `GET /cat/etiqueta-inexistente-987654?json=true` | `Accept: application/json`. `200` con metadatos, entre ellos `id` y `tags`. La etiqueta inexistente devuelve `404`. El parámetro `json=true` solicita metadatos en lugar de una imagen. |

Las peticiones directas están en `bruno/v1/apis-publicas/`. Laravel consulta por HTTPS con 2 s para conectar, 4 s por intento y hasta dos intentos ante errores transitorios. Caché de una hora para Dog CEO y cinco minutos para CATAAS. Solo se guardan respuestas válidas. El endpoint propio devuelve `200` completo o parcial, o `503` con ambos fallos, y registra incidentes sin reenviar mensajes internos. Flet consumirá solo la API de la tienda.

[Dog CEO](https://dog.ceo/dog-api/documentation/) · [CATAAS](https://cataas.com/doc.html) · [Importar en Insomnia](https://developer.konghq.com/insomnia/import-export/)
