# Arquitectura y ejecución de Flet

La aplicación de Desempeño está en [`mobile/`](../mobile/) y usa la API REST v1 de Laravel para compartir catálogo, inventario y usuarios con Breeze.

- [`main.py`](../mobile/main.py) coordina el inicio y la restauración de sesión. [`config.py`](../mobile/config.py) centraliza la URL de la API.
- [`models.py`](../mobile/models.py) representa las entidades. [`services/`](../mobile/services/) concentra el acceso HTTP y el procesamiento de datos. [`ui/screens/`](../mobile/ui/screens/) contiene las pantallas. [`ui/components.py`](../mobile/ui/components.py) contiene controles reutilizables y [`validators.py`](../mobile/validators.py) valida los formularios.
- Los roles administrador y empleado consultan el catálogo y gestionan existencias. Crear, editar y eliminar catálogo, así como editar y eliminar movimientos, son acciones de administrador. Laravel aplica los permisos en la API.
- Los tokens de Sanctum se conservan con Flet Secure Storage. La aplicación verifica la sesión con `/me` y solicita su revocación con `/logout`.
- Los temas claro y oscuro comparten estados de carga, error, alerta, confirmación y consulta vacía.

La [guía móvil](../mobile/README.md) documenta la configuración comprobada en procesos Python independientes para Windows y Chrome del Motorola por USB. La [matriz de Desempeño](../mobile/docs/MATRIZ_DESEMPENO.md) reúne las evidencias.
