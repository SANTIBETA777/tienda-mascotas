# Preparación de la entrega de Desempeño

- [README y ejecución](../README.md)
- [Matriz D01–D52](MATRIZ_DESEMPENO.md)
- [Guion de 12 minutos](GUION_VIDEO_DESEMPENO.md)
- [Presentación PowerPoint](Presentacion_Desempeno.pptx)

## Evidencias para la entrega

| Evidencia | Resultado actual |
|---|---|
| Catálogo y Dashboard | El lote de producción `DEMO-AE090D` conserva cinco categorías, diez productos y 87 unidades. Las capturas de Windows muestran ambos temas con datos reales. |
| Inventario e historial | La salida #21 retiró cinco unidades del producto #12. Se comprobó el historial por producto, tipo y fecha. Se conserva el lote para el video. |
| Roles y errores | La interfaz Windows y las políticas diferencian administrador y empleado. Revocación real `204` y posterior `401`, rechazo real `422` por stock y prueba de conexión inducida con reintento. |
| Equipo físico | Chrome del Moto G9 Plus por USB en 8560 verificó los temas, la sincronización en ambos sentidos, la restauración al reabrir Chrome y el cierre de sesión. Categoría #9 y producto #16 con marcador `AUD-6B92D4` retirados tras la prueba. |
| Archivo de presentación | PowerPoint local con capturas del diseño definitivo en claro y oscuro. |
| Video | Guion de 12 minutos. Pendiente grabar, revisar y obtener el enlace. |

## Resultados de auditoría

- Flet Windows y Chrome del Motorola se comprobaron contra producción. Breeze mostró los diez productos del lote. La lectura final confirmó los 12 movimientos y 87 unidades, incluida la salida #21.
- Flet aprobó 145 pruebas y `pip check`. Laravel aprobó 118 pruebas y 2.450 aserciones en la base aislada. Una prueba de respaldo B2 quedó omitida por requerir una instancia MariaDB TLS desechable. La evidencia previa de B2 en producción se conserva en Conocimiento.
- `git diff --check` y la revisión adicional de archivos sin seguimiento no detectaron problemas de espacios. La inspección de candidatos no encontró tokens ni credenciales de producción. Las coincidencias literales correspondían a pruebas.

## Ficha para Q10

| Entregable | Referencia | Estado |
|---|---|---|
| Repositorio GitHub | [Tienda de Mascotas](https://github.com/SANTIBETA777/tienda-mascotas) | Conocimiento publicado. Desempeño preparado localmente, pendiente de publicación. |
| Video de Desempeño | [Guion](GUION_VIDEO_DESEMPENO.md) | Pendiente de grabación y enlace. |
| Presentación de Desempeño | [PowerPoint](Presentacion_Desempeno.pptx) | Disponible localmente. Compartir el enlace definitivo al publicar. |
| Conocimiento | [Ficha del instrumento](../../docs/ENTREGA_CONOCIMIENTO.md) | Conservar los enlaces existentes. Entregar los accesos de evaluación por el canal privado indicado. |

El instrumento Desempeño solicita repositorio GitHub, video y presentación. El APK queda fuera de la entrega.

## Archivos candidatos y commit

Mensaje propuesto para cuando se autorice la publicación.

```text
Completar aplicación móvil y entregables de Desempeño
```

La revisión comprende las 41 rutas de `mobile/` que figuran abajo y dos documentos actualizados tras el cierre del incidente de acceso. Se excluyen entornos, cachés, credenciales, datos locales y capturas auxiliares.

```text
docs/CONTROL_CONOCIMIENTO.md
docs/ENTREGA_CONOCIMIENTO.md
mobile/README.md
mobile/config.py
mobile/docs/ENTREGA_DESEMPENO.md
mobile/docs/GUION_VIDEO_DESEMPENO.md
mobile/docs/MATRIZ_DESEMPENO.md
mobile/docs/Presentacion_Desempeno.pptx
mobile/main.py
mobile/models.py
mobile/requirements.txt
mobile/services/api_client.py
mobile/services/auth_service.py
mobile/services/categorias_service.py
mobile/services/movimientos_service.py
mobile/services/productos_service.py
mobile/services/recursos_mascotas_service.py
mobile/services/resumen_service.py
mobile/tests/test_api_client.py
mobile/tests/test_auth_service.py
mobile/tests/test_categoria_validators.py
mobile/tests/test_categorias_screen.py
mobile/tests/test_categorias_service.py
mobile/tests/test_dashboard_screen.py
mobile/tests/test_dashboard_services.py
mobile/tests/test_inventario_historial.py
mobile/tests/test_movimientos_service.py
mobile/tests/test_producto_validators.py
mobile/tests/test_productos_screen.py
mobile/tests/test_productos_service.py
mobile/tests/test_session_navigation.py
mobile/tests/test_text_control_characters.py
mobile/tests/test_validators.py
mobile/ui/components.py
mobile/ui/screens/categorias.py
mobile/ui/screens/dashboard.py
mobile/ui/screens/historial.py
mobile/ui/screens/inventario.py
mobile/ui/screens/login.py
mobile/ui/screens/productos.py
mobile/ui/screens/resumen.py
mobile/ui/styles.py
mobile/validators.py
```
