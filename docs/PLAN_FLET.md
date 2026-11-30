# Plan de aplicación móvil Android

## Contrato y módulos

Crear un proyecto móvil separado dentro del repositorio cuando se autorice esa etapa. Organizar `config` para origen y timeouts, `services` para HTTPX asíncrono, `models` para datos y paginación, `session` para autenticación y revocación, `views` y `components` para pantallas y controles. Concentrar Bearer, códigos HTTP y JSON en un cliente. Representar importes con Decimal. La única URL de servicios de la app es Laravel. Los recursos de mascotas muestran metadatos y recursos locales de interfaz.

- Login, dashboard de indicadores y gráficos, productos, categorías, inventario, recursos para mascotas y perfil. Navegación inferior, con acceso contextual a formularios y detalles.
- Ambos roles leen el catálogo, actualizan stock y registran entradas y salidas. Administrador crea, edita y elimina catálogo, edita o elimina movimientos y puede dar de alta empleados. La API decide cada permiso.
- Usar token Sanctum durante la sesión. Para persistir la sesión, usar almacenamiento seguro nativo y verificar con `/me`. Revocar con `/logout`, limpiar localmente ante `401` y conservar perfil ante `403`. Mantener la contraseña fuera de archivos, registros y persistencia.

## Identidad aprobada

Inter. Verde principal `#166534`, secundario `#22C55E`, fondo `#F8FAFC`, tarjetas `#FFFFFF`, texto `#1E293B`. Bordes redondeados y sombras suaves. Pantallas con estados de carga, vacío, error y confirmación.

## Entornos y etapas

1. Preparar un entorno separado con Python 3.13, Flet y HTTPX. Configurar API local de pruebas en loopback y origen HTTPS aparte en producción.
2. Construir sesión y catálogo de lectura. Probar paginación, filtros, `401`, `403`, `422`, `429` y fallos de red con transporte simulado y con la API de pruebas.
3. Empaquetar una prueba temprana con `flet build apk --python-version 3.13`. Validar Android SDK, JDK 17, TLS y conectividad desde un teléfono físico hacia el host HTTPS.
4. Agregar escritura de catálogo, stock e inventario en incrementos. Confirmar transacciones, errores de validación y conflicto, actualización del resumen y protección por rol.
5. Incorporar recursos servidos por Laravel y probar `200` parcial y `503`. Validar logout, expiración y recuperación de conexión. Generar el APK académico con la misma configuración probada.

Esta etapa es de planificación. El repositorio de Laravel no depende del runtime de Flet.
