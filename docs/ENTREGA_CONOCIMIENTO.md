# Entrega de Conocimiento

| Entregable | Ubicación |
|---|---|
| Código fuente | [Repositorio privado](https://github.com/SANTIBETA777/tienda-mascotas) |
| Aplicación web en producción | [Tienda de Mascotas](https://tienda-mascotas-santibeta.alwaysdata.net) |
| API REST v1 con HTTPS | [URL base de la API](https://tienda-mascotas-santibeta.alwaysdata.net/api/v1) · [Rutas y roles](../README.md#api) · [Estado de la aplicación](https://tienda-mascotas-santibeta.alwaysdata.net/ready) |
| Scramble en producción | [Interfaz](https://tienda-mascotas-santibeta.alwaysdata.net/docs/api) |
| OpenAPI JSON | [Especificación OpenAPI](https://tienda-mascotas-santibeta.alwaysdata.net/docs/api.json) |
| Video explicativo | [Ver video en Vidyard](https://share.vidyard.com/watch/ybs5cAscMpEGZ7MCZbjYkA) · [Guion](GUION_VIDEO_CONOCIMIENTO.md) |
| Presentación PowerPoint | [Descargar presentación final](Tienda_Mascotas_Presentacion_Final.pptx?raw=true) |
| Evidencias y estado | [Matriz de control](CONTROL_CONOCIMIENTO.md) |
| Colecciones | `bruno/`, `bruno-humo/` y `insomnia/` |

## Entrega privada de cuentas

Para acceder a Scramble y a OpenAPI JSON en producción, inicia sesión en Breeze con una cuenta de administrador.

Las cuentas de evaluación de administrador y empleado están listas para entregarlas al docente de forma privada en Q10. Controla su vigencia y revoca tokens o deshabilita las cuentas al finalizar la evaluación. El informe, el video y el repositorio solo identifican el rol y el flujo de autenticación.

## Verificación manual en producción

| Comprobación informada por el estudiante | Resultado |
|---|---|
| Inicio de sesión de administrador | Correcto |
| Inicio de sesión de empleado | Correcto |
| Acceso a Scramble como administrador | Permitido |
| Acceso a Scramble como empleado | `403 Forbidden` |

El límite general ya está [verificado en Alwaysdata](RESULTADOS_PRUEBAS.md#límite-general-de-peticiones).

## Entrega al docente

1. En GitHub, usa **Settings → Collaborators → Add people** para invitar al docente al repositorio privado. Comparte el [README con los entregables](../README.md#entregables--instrumento-conocimiento) cuando acepte la invitación.
2. Comparte las credenciales de evaluación de administrador y empleado de forma privada en Q10.
