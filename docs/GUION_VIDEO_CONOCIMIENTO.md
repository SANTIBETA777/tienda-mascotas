# Guion para video de Conocimiento

Duración objetivo de 12 a 14 minutos. Usa la base de pruebas para las operaciones de escritura y oculta secretos, respuesta de login, cabeceras Bearer y configuración privada durante la captura.

| Tiempo | Pantalla o acción | Explicación sugerida |
|---|---|---|
| 0:00–1:00 | Portada con nombre del estudiante, instrumento y docente James Mosquera Rentería | Presenta la tienda, los roles y el objetivo del backend. |
| 1:00–2:30 | Bruno, carpeta `apis-publicas`, peticiones Dog CEO y CATAAS | Muestra los `200` y los `404` de casos inexistentes. Explica la estructura de razas y etiquetas. |
| 2:30–4:00 | `app/Services/RecursosMascotas.php`, controlador API y petición de recursos | Señala timeout, reintentos, caché y registro. Muestra un `200` real. Para explicar `503`, abre el caso controlado en `tests/Feature/RecursosMascotasTest.php`. |
| 4:00–5:45 | `routes/api.php`, carpetas `Controllers/Api/V1`, `Requests`, `Resources` y `Policies` | Sigue GET productos desde ruta hasta su JSON. Explica acceso de ambos roles a lectura y ajuste de stock, y edición administrativa. |
| 5:45–7:45 | Bruno `Pruebas`, Runner y sección de autenticación | Muestra códigos de login, perfil y logout en el resumen del Runner y cómo se guarda el token en tiempo de ejecución. Evita expandir la respuesta de login. |
| 7:45–9:45 | Bruno seguridad y catálogo | Muestra `401`, `403`, `422`, preparación de `429` y `Retry-After`. Abre los filtros, `meta` y `links`, y explica la validación. |
| 9:45–11:30 | `/docs/api` y `/docs/api.json` | En local, muestra el contrato. Si producción está verificada, muestra el acceso del administrador y el rechazo de invitado y empleado. Si falta, muestra el caso automatizado que cubre el gate. |
| 11:30–13:15 | Paneles de Sentry y Better Stack | Muestra el evento HTTP de la API `959ae87711294ae096c06e33d9793f52` en Sentry y el evento `api.request` con estado `503` en Better Stack que constan en los resultados de la auditoría. Explica que el fallo se simuló con una petición interna en Alwaysdata. Usa `/up` para distinguir disponibilidad de registros. |
| 13:15–14:00 | Resumen de pruebas y conclusión | Muestra los resultados reales de la última corrida y qué aprendiste sobre tokens, transacciones y fallos externos. |

Comandos de preparación local desde la raíz:

```powershell
php -d xdebug.mode=off vendor/bin/phpunit --do-not-cache-result
php artisan route:list --path=api/v1 --no-interaction
php -S 127.0.0.1:8010 -t public tests/Support/bruno-server.php
```
