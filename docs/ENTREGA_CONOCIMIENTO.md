# Entrega de Conocimiento

| Entregable | Ubicación |
|---|---|
| Código fuente | [Repositorio público](https://github.com/SANTIBETA777/tienda-mascotas) |
| Aplicación web en producción | [Tienda de Mascotas](https://tienda-mascotas-santibeta.alwaysdata.net) |
| API REST v1 con HTTPS | [Prefijo de la API REST](https://tienda-mascotas-santibeta.alwaysdata.net/api/v1) · [Rutas y roles](../README.md#api) · [Estado de la aplicación](https://tienda-mascotas-santibeta.alwaysdata.net/ready) |
| Scramble en producción | [Interfaz](https://tienda-mascotas-santibeta.alwaysdata.net/docs/api) |
| OpenAPI JSON | [Especificación OpenAPI](https://tienda-mascotas-santibeta.alwaysdata.net/docs/api.json) |
| Video explicativo | [Ver video en Vidyard](https://share.vidyard.com/watch/ybs5cAscMpEGZ7MCZbjYkA) |
| Presentación PowerPoint | [Descargar presentación final](Tienda_Mascotas_Presentacion_Final.pptx?raw=true) |
| Evidencias y estado | [Matriz de control](CONTROL_CONOCIMIENTO.md) |
| Colecciones | `bruno/`, `bruno-humo/` y `insomnia/` |

## Entrega privada de cuentas

Para acceder a Scramble y a OpenAPI JSON en producción, inicia sesión en Breeze con una cuenta de administrador.

Las cuentas de evaluación de administrador y empleado están listas para entregarlas al docente de forma privada en Q10. Controla su vigencia y revoca tokens o deshabilita las cuentas al finalizar la evaluación. El informe, el video y el repositorio solo identifican el rol y el flujo de autenticación.

La cuenta administradora de evaluación requiere la contraseña actualizada el 6 de diciembre de 2026. Sus accesos anteriores se invalidaron y la comprobación cerró las sesiones y tokens temporales. Usa el acceso actualizado para la entrega privada al docente.

## Verificación manual en producción

| Comprobación informada por el estudiante | Resultado |
|---|---|
| Inicio de sesión de administrador | Correcto |
| Inicio de sesión de empleado | Correcto |
| Acceso a Scramble como administrador | Permitido |
| Acceso a Scramble como empleado | `403 Forbidden` |

El límite general ya está [verificado en Alwaysdata](RESULTADOS_PRUEBAS.md#límite-general-de-peticiones).

## Entrega al docente

El video de Conocimiento y la presentación final están disponibles en los enlaces de esta ficha. Consulta los [entregables de Desempeño](../mobile/docs/ENTREGA_DESEMPENO.md) para el video y la presentación móvil. El envío de los accesos en Q10 queda pendiente de confirmación.

1. Comparte el [README con los entregables](../README.md#producción-y-entregables). El docente puede abrir el repositorio público y descargar la presentación sin invitación.
2. Comparte las credenciales de evaluación de administrador y empleado de forma privada en Q10.
