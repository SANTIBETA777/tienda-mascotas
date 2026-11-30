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

- `npm ci` y `npm run build` con Node 24.22.3 y npm 11.19.1 generaron el manifiesto. Scramble exportó 26 operaciones sin tipos desconocidos.
- En un clon local limpio de `c2371d5` sin `.env`, `vendor` ni `node_modules` se instalaron las dependencias desde los dos locks. Pasaron los requisitos PHP de producción y el manifiesto de Vite coincidió por SHA-256 con el de una compilación aislada anterior. Vite necesitó acceso HTTPS para descargar Instrument Sans. `composer audit --locked` y `npm audit` no reportaron vulnerabilidades. PHP comprobó el acceso de escritura a `storage` y `bootstrap/cache` en el equipo local.
- Insomnia queda en formato Postman v2.1. Se comprobó estructura, 40 operaciones y credenciales por variable. La ejecución del importador gráfico sigue pendiente.
- Las pruebas de extremo a extremo de Sentry, Better Stack, Backblaze B2 y Resend dependen de un entorno externo autorizado. El código de preparación y los comandos verificados por inspección están en [INTEGRACIONES.md](INTEGRACIONES.md).
- Colección de humo: ocho peticiones y ocho aserciones con administrador, y ocho con empleado. Los dos tokens se revocaron y los conteos volvieron al estado inicial.
