# Control del instrumento de Conocimiento

Fuente de alcance disponible: misión suministrada por el estudiante. La rúbrica íntegra del docente no apareció en los archivos del proyecto. Cada fila es un grupo con evidencia propia. Solo los grupos marcados **Verificado** computan en el porcentaje.

| Requisito | Estado | Evidencia | Archivo o ruta | Prueba realizada | Acción pendiente | Responsable |
|---|---|---|---|---|---|---|
| Git y repositorio | Verificado | Rama main y origen verificados al inicio | Git | Comparación con origin/main | Publicar solo con autorización final | Codex |
| Build Vite y lock npm | Verificado | Node 24.22.3, npm 11.19.1, manifiesto generado | package-lock.json, public/build | npm ci y npm run build | — | Codex |
| Clon limpio y build de entrega | Verificado | Instalación aislada desde los dos locks y mismo SHA-256 del manifiesto | deploy/build.sh, docs/RESULTADOS_PRUEBAS.md | Clon local de c2371d5, Composer y Vite | — | Codex |
| MySQL y aislamiento | Verificado | Base exclusiva validada por guard | tests/Support/TestDatabaseGuard.php | PHPUnit en tienda_mascotas_api_test | — | Codex |
| Seguridad de cuentas y Breeze | Verificado | Alta web condicionada, seeder sin usuarios y aprovisionamiento oculto | routes/auth.php, ProvisionAdministrator | 99 pruebas, incluidas las nuevas restricciones | — | Codex |
| Sanctum, roles, CRUD y filtros | Verificado | 26 operaciones con filtro por categoría y paginación | /api/v1, Resources, Policies | PHPUnit | — | Codex |
| Recursos externos, caché y errores | Verificado | Cliente Laravel y errores controlados | RecursosMascotas, RecursosMascotasTest | PHPUnit | — | Codex |
| Dog CEO y CATAAS en vivo | Verificado | HTTP 200 de ambos y caso 404 de cada proveedor | bruno/apis-publicas | cURL TLS y Bruno | — | Codex |
| Scramble local y contrato | Verificado | OpenAPI 3.1 con 26 operaciones, filtro categoría y gate | docs/openapi.json, config/scramble.php | Exportación estricta y PHPUnit | — | Codex |
| Suite Laravel | Verificado | 99 pruebas y 2.096 aserciones | tests/Feature | PHPUnit íntegro | — | Codex |
| Bruno completo | Verificado | 40 peticiones y 41 aserciones; cero datos o tokens temporales | bruno/, docs/RESULTADOS_PRUEBAS.md | Motor de Bruno instalado en VS Code | — | Codex |
| Humo para producción | Preparado | Dos corridas locales de ocho peticiones, una por rol | bruno-humo/ | 16 aserciones aprobadas y revocación comprobada | Repetir en el origen HTTPS real | Estudiante |
| Colección Insomnia | Preparado | 40 solicitudes exportadas como Postman v2.1 | insomnia/ | JSON y conteo verificados | Importar y comprobar en Insomnia | Estudiante |
| Sentry local | Verificado | SDK y filtrado por lista permitida | config/sentry.php, ProductionReadinessTest | Prueba del filtrado y versiones Composer | — | Codex |
| Logs API y estado de BD | Verificado | Payload mínimo y disponibilidad | app/Http/Middleware, /ready | Http fake y prueba de /ready | — | Codex |
| Sentry y Better Stack remotos | Preparado | Comandos de señal y heartbeat | docs/INTEGRACIONES.md | Faltan cuentas, origen y claves | Configurar y confirmar recepción | Estudiante |
| B2 y Resend remotos | Preparado | SDK, variables y comandos de comprobación | docs/INTEGRACIONES.md | Faltan cuentas y verificación | Configurar, enviar y restaurar en entorno aislado | Estudiante |
| Scheduler local | Verificado | Purga diaria con heartbeat opcional | routes/console.php | schedule:list | — | Codex |
| Compatibilidad del destino SQL | Pendiente | Modelo verificado en MySQL 9.1; MySQL 8.4 y MariaDB por validar | deploy/compose.yaml | Sin servidor de destino | Ensayar migraciones y concurrencia | Estudiante |
| Despliegue, HTTPS y respaldo | Preparado | Docker, configuración y guía | deploy/, docs/DESPLIEGUE.md | Sin entorno externo autorizado | Aprovisionar, desplegar y probar restauración | Estudiante |
| Guion y entrega | Verificado | Guion de 14 minutos y ficha | docs/GUION_VIDEO_CONOCIMIENTO.md, docs/ENTREGA_CONOCIMIENTO.md | Revisión cruzada con flujos y rutas | — | Codex |
| Diapositivas | Verificado | 11 diapositivas, tablas y dos diagramas | docs/TIENDA_MASCOTAS_CONOCIMIENTO.pptx | Lectura con python-pptx y comprobación de todos los XML | — | Codex |
| Evidencia pública y video | Pendiente | Guion y sección de entrega | docs/ENTREGA_CONOCIMIENTO.md | Sin URL pública, ni video, ni paneles remotos | Publicar y grabar al verificar el host | Estudiante |
| Preparación Flet | Verificado | Arquitectura, roles, diseño y APK previstos | docs/PLAN_FLET.md | Contrato contrastado con la API | — | Codex |
| Rúbrica original | Pendiente | Se usó la misión suministrada | Documento del docente | Archivo original ausente del espacio de trabajo | Adjuntar si se requiere contraste formal | Estudiante |
