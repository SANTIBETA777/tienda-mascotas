# Matriz final de Desempeño

Fuentes normativas: `1.Conocimiento (2).docx`, `2.Desempeno (2).docx` y el Ejercicio 4 de `6.practica en clases (2).docx`. Los identificadores agrupan cláusulas relacionadas.

**Criterio de evidencia.** La integración real en Windows se ejecutó contra la API de producción. La prueba controlada verifica el comportamiento de Flet ante fallos inducidos localmente. La prueba automatizada de períodos cruzados cubre el cambio de año y varios meses con actividad. En producción se registró actividad únicamente en el período real de evaluación. Android en modo desarrollo se registra por separado de una aplicación instalada.

| ID | Requisito del instrumento | Evidencia disponible | Estado y cierre |
|---|---|---|---|
| D01 | Continuación del mismo proyecto de tienda de mascotas en Flet. | Los modelos y la relación categoría–productos del Ejercicio 4 se conservan. `DEMO-AE090D` comparte inventario y catálogo entre Breeze, la API y Flet Windows. | Verificado. La sincronización desde el Motorola se verificó en D43. |
| D02 | Uso de la API v1 de producción para obtener y guardar los datos, sin base local. | API configurada en `config.py`. CRUD y sincronización real verificados. | Verificado. |
| D03 | Estructuras de control, funciones, programación orientada a objetos y custom controls por herencia y composición. | `validators.py` ramifica las validaciones, `ResumenService.actividad()` recorre los movimientos, `InventoryPanel` compone estados y controles y lo especializan `InventarioScreen` e `HistorialScreen`. | Verificado en código y pruebas. El recorrido del estudiante corresponde a D50. |
| D04 | Diseño modular y MVC adaptado a Flet. | `models.py` define entidades, `ui/screens/` representa vistas y eventos, `SessionNavigation` coordina la sesión y los servicios usan el cliente HTTP central. | Verificado. |
| D05 | Cliente HTTP con Bearer, JSON, filtros y paginación. | `ApiClient`, pruebas de transporte y consultas reales paginadas. | Verificado. |
| D06 | Inicio de sesión, almacenamiento local del token y cierre de sesión. | En Windows se comprobaron ambos roles, almacenamiento seguro y revocación con `204` y posterior `401`. Chrome del Moto G9 Plus comprobó inicio, restauración y cierre de la sesión de administrador. | Verificado en Windows. D28 y D29 registran las comprobaciones del ciclo de sesión. |
| D07 | Indicadores de carga y mensajes comprensibles. | `StatusMessage` y reintento en ventana Windows con indicador observado. | Verificado. |
| D08 | Controles avanzados de Flet. | DataTable, AlertDialog, DatePicker, Dropdown y NavigationDrawer renderizados en Windows. | Verificado. |
| D09 | Uso efectivo de los controles en navegación, listados y formularios. | Selección por rol, historial, filtros, edición y confirmaciones verificados. | Verificado. |
| D10 | «401: el token no es válido o venció; la aplicación debe llevar al usuario al inicio de sesión». | `test_authenticated_401_clears_storage_memory_and_returns_to_login` controla la transición. Windows confirmó HTTP `401` al reutilizar el token revocado. | Verificado con respuesta real y transición automatizada. |
| D11 | 403 por falta de permiso, con aviso y acciones ocultas. | Policies de catálogo y movimientos, `RolesTest.php` y pruebas de error en Flet. La sesión de empleado en Windows ocultó crear, editar y eliminar catálogo, además de editar y eliminar movimientos. | Verificado mediante pruebas y la interfaz real. La revisión del lote usó GET. |
| D12 | «422: errores de validación; mostrar el mensaje de cada campo en el formulario». | Laravel rechazó una salida sin stock y Flet mostró el mensaje debajo de Cantidad. La suite cubre errores en varios campos. | Verificado. |
| D13 | «Sin conexión o servidor caído: mostrar un aviso y permitir reintentar, sin que la aplicación se cierre». | Fallo local inducido en Flet Desktop, aviso y carga visibles, reintento real recuperó los indicadores. | Verificado con prueba controlada. |
| D14 | «Campos numéricos: validación que rechace caracteres no numéricos, con mensajes de error claros». | Pruebas de formularios con stock, cantidad y precio inválidos. Precio permite punto decimal según el contrato. | Verificado localmente. |
| D15 | Uso obligatorio de DatePicker. | Selección de ambos extremos, consulta real y limpieza de filtros. | Verificado. |
| D16 | Validación de mínimos, máximos y caracteres especiales en campos de texto. | `test_text_control_characters.py` cubre caracteres de control y Unicode válido. `test_categoria_validators.py`, `test_producto_validators.py` y `test_validators.py` cubren límites, bytes UTF-8 y valores obligatorios. | Verificado con pruebas automatizadas. |
| D17 | Dropdown con opciones de clasificación de la API. | Categorías reales consultadas y usadas en Productos. | Verificado. |
| D18 | «Confirmación: Dialogs de confirmación antes de operaciones críticas (crear, editar o eliminar registros)». | Dialogs reales en CRUD e Inventario. Pruebas de cancelación y bloqueo de duplicados. | Verificado. |
| D19 | «La validación en la aplicación no reemplaza la de la API: ambas deben existir, y los errores 422 de la API también deben mostrarse». | Formularios inválidos locales se detienen antes del envío. El rechazo real por existencias negativas se muestra junto al campo. | Verificado. |
| D20 | BarChart comparativo de indicadores por períodos con datos de la API. | Captura real de Windows con 101 unidades de entrada y 14 de salida en diciembre para `DEMO-AE090D`. Las pruebas cubren meses múltiples. | Verificado. |
| D21 | PieChart de distribución por clasificación con datos de la API. | El empleado vio dos productos por cada una de las cinco categorías de `DEMO-AE090D`, con leyenda y gráfico reales. | Verificado. |
| D22 | LineChart de tendencia del indicador principal con datos de la API. | Balance mensual de 87 unidades en el lote real y meses previos sin actividad. `test_dashboard_services.py` cubre múltiples meses y cambio de año. | Verificado. |
| D23 | DataTable con columnas ordenables. | Ordenación de la página visible comprobada en Windows. | Verificado. |
| D24 | Temas claro y oscuro mediante Theme y ThemeMode. | Flet Windows y Chrome del Moto G9 Plus mostraron ambos temas con datos reales. La presentación incorpora las capturas Windows del Dashboard. | Verificado. |
| D25 | Colores coherentes en éxito, error y alerta. | Estados compartidos en `ui/components.py` y aviso Agotado. | Verificado. |
| D26 | Iconografía consistente y acorde al dominio. | Menú, indicadores y avisos verificados en Windows. | Verificado. |
| D27 | Pantalla de inicio de sesión contra `POST /api/v1/login`. | Autenticación real para los dos roles. | Verificado. |
| D28 | Persistencia de la sesión tras cerrar y reabrir mientras el token sea válido. | Cliente Windows reabierto recuperó el token y `GET /me` respondió `200`. Tras detener completamente Chrome en el Motorola, un proceso nuevo abrió el mismo origen USB y recuperó el Dashboard autenticado con el mismo resumen. | Verificado en Windows y Chrome. |
| D29 | Cierre de sesión con revocación del token en el servidor. | Cierre en Windows `204` y reutilización del mismo token `401`. La prueba de navegación comprueba la vuelta al login y la limpieza del almacenamiento. | Verificado en Windows mediante reutilización directa del token. En Chrome se comprobó el mensaje «Sesión cerrada», que Flet muestra tras confirmar `204`, y el retorno al login después de recargar. |
| D30 | Opciones por rol, gestión de productos y clasificación. | CRUD real y categorías obtenidas de la API. Empleado con catálogo de consulta. | Verificado. |
| D31 | Historial con DataTable paginado. | Windows verificó las 12 filas del lote y la API devolvió tres páginas de cinco, cinco y dos filas. La prueba histórica cambió entre tres páginas del historial. | Verificado. |
| D32 | Búsqueda del historial con filtros de la API. | En Windows, el empleado filtró por producto #12, salida y fecha. El resultado fue únicamente el movimiento #21, de cinco unidades. | Verificado. |
| D33 | Editar o eliminar registros del historial. | Flet editó el movimiento #6 y luego lo eliminó en producción. Stock confirmado tras ambos pasos. | Verificado. |
| D34 | Dashboard con indicadores clave y comparaciones del dominio. | Totales de `/resumen` y barras por mes desde el historial paginado. | Verificado. |
| D35 | Tendencia y últimos registros. | El balance mensual real fue 87 y los últimos IDs del Dashboard fueron #21, #20, #19, #18 y #17. | Verificado. |
| D36 | Regla de negocio diferencial. | Laravel calcula entradas, salidas y ajustes, y rechaza stock negativo. | Verificado. |
| D37 | Aviso visual de la condición de negocio. | Agotado comprobado con stock cero real. | Verificado. |
| D38 | Historial de eventos de la regla. | Movimientos reales con fecha, responsable, motivo y producto. | Verificado. |
| D39 | Información de la API pública a través del endpoint del proyecto. | Respuesta `200` con 111 razas de Dog CEO y datos de CATAAS para ambos roles. | Verificado. |
| D40 | Estructura prescrita de archivos y módulos. | Punto de entrada, config, cliente, servicios, modelos, pantallas, componentes y validadores. | Verificado. |
| D41 | Uso efectivo de la API v1 de producción y navegación entre pantallas. | Las pantallas y el acceso por rol se verificaron en Windows contra producción. El administrador recorrió Dashboard, Categorías y Productos en Chrome del Motorola conectado por USB a producción. | Verificado. |
| D42 | Actualización de listados y gráficos después de crear, editar o eliminar registros. | La salida #21 actualizó existencias, indicadores, actividad e historial. En el teléfono se comprobó el producto #16 recién creado, el cambio de nombre en el listado y la distribución al retirarlo. Las pruebas de categorías y productos cubren las confirmaciones y el redibujo tras cada operación. | Verificado con operación real de inventario y pruebas de regresión de catálogo. |
| D43 | Sincronización bidireccional entre el móvil y la aplicación web. | La categoría temporal #9 creada desde el Motorola apareció con el mismo ID en el selector de Breeze. El producto temporal #16 creado desde Breeze apareció con el mismo ID en Flet del Motorola. La edición desde Flet se reflejó en Breeze. | Verificado en el Moto G9 Plus mediante Chrome y USB. |
| D44 | Proyecto Flet completo, con la estructura prescrita, en GitHub. | El código, las pruebas y los documentos de `mobile/` están en GitHub desde `d60a489`. | Verificado en `main`. |
| D45 | Archivo requirements.txt con dependencias. | Dependencias directas de ejecución fijadas en 1.1.4. La auditoría ejecutó `pip check`: sin dependencias rotas. El README identifica los extras de escritorio y navegador. | Verificado. |
| D46 | README de instalación, URL y ejecución. | [README móvil](../README.md). | Verificado localmente. |
| D47 | .gitignore apropiado y publicación sin tokens ni credenciales. | Git excluye entornos, bytecode, almacenamiento de Flet, archivos de entorno, credenciales y llaves. Se revisaron las coincidencias del escaneo de los candidatos. | Verificado para el conjunto revisado. |
| D48 | Commits en español. | El commit `d60a489` lleva el mensaje «Completar aplicación móvil y entregables de Desempeño». | Verificado. |
| D49 | Video con presentación del estudiante y demostración completa con ambos roles. | El estudiante confirmó la grabación. El [video final](https://share.vidyard.com/watch/5mRv4wFYxeUuhqXva3iPif) respondió `200`. La auditoría técnica verificó los módulos y los roles. | Parcial. La cobertura audiovisual de la presentación y de ambos roles queda por confirmar. |
| D50 | Video con sincronización móvil–web, errores controlados y recorrido por el código. | La auditoría técnica verificó ambas direcciones desde el Motorola y los errores controlados. El video final está disponible. | Parcial. La inclusión de esas demostraciones y el recorrido de código en el video queda por confirmar. |
| D51 | PowerPoint con propósito, objetivos, problema, tecnologías, arquitectura, capturas y conclusiones. | Presentación revisada con capturas del diseño definitivo de Flet Windows, en claro y oscuro, usando `DEMO-AE090D`. | Verificado en GitHub. |
| D52 | Enlaces de GitHub, video y PowerPoint para la entrega. | La [ficha de entrega](ENTREGA_DESEMPENO.md) reúne el repositorio, el video final accesible y el PowerPoint final. | Verificado para la disponibilidad de enlaces. Envío en Q10 pendiente de confirmación. |

## Siete módulos funcionales

| Módulo del profesor | Correspondencia |
|---|---|
| Inicio de sesión | D06, D27–D30 |
| Gestión de productos | D17–D19, D30, D42 |
| Clasificación | D17, D21, D30, D42 |
| Historial | D15, D23, D31–D33 |
| Dashboard | D20, D22, D34–D35 |
| Regla de inventario | D36–D38 |
| Información de la API pública | D39 |

Las comprobaciones de Windows y del Motorola usaron la API de producción. En el Motorola se probó la versión web de Flet por USB. La ejecución nativa de Android queda sin verificar. Las pruebas automatizadas de errores y períodos sintéticos se consignan como tales. El apartado de entregables del profesor pide repositorio, video y PowerPoint. No exige APK.
