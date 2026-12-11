# Tienda de Mascotas móvil

Aplicación Flet de Desempeño y Producto. Ofrece catálogo, inventario, historial y Dashboard sobre la API REST v1 que también utiliza el proyecto Laravel. Comparte usuarios y datos con Breeze. En Android permite consultar lecturas guardadas en SQLite y exportar reportes Excel y PDF.

## Entorno local

El entorno comprobado usa Python 3.13.5 de 64 bits y Flet 1.1.4. [`requirements.txt`](requirements.txt) fija `flet`, `flet-charts` y `flet-secure-storage` en 1.1.4. Crea el entorno virtual desde `mobile/` con ese intérprete.

```powershell
python -m venv .venv
& .\.venv\Scripts\python.exe -m pip install -r requirements.txt
& .\.venv\Scripts\python.exe -m pip install "flet[desktop,web]==1.1.4"
& .\.venv\Scripts\python.exe -m pip check
```

El extra `desktop` se utiliza para Windows y `web` para servir Flet en Chrome del Motorola. El cliente de escritorio puede descargarse al iniciar por primera vez.

## Configuración de la API

[`config.py`](config.py) define `API_BASE_URL` con el [prefijo de producción](https://tienda-mascotas-santibeta.alwaysdata.net/api/v1). La sesión guardada se valida con `GET /me` al iniciar.

## Instalar en Android

El paquete `com.tiendamascotas.app` se probó en un Moto G9 Plus con Android 11. Descarga `tienda-mascotas.apk` en Android y ábrelo desde **Descargas**. Si Android solicita permiso para instalar desde esa fuente, revisa el archivo y confirma la instalación. También puedes conectar el teléfono por USB, habilitar la depuración y ejecutar `adb install -r tienda-mascotas.apk`.

El APK 1.0.0 publicado ocupa 156.326.354 bytes. SHA-256 `93b27a8cc0772382e2e5a33e2ef9d47641a632bd096cf97f7125c632fa980ddc`. [Descargar APK](https://github.com/SANTIBETA777/tienda-mascotas/releases/download/v1.0.0/tienda-mascotas.apk) · [Notas de la versión](https://github.com/SANTIBETA777/tienda-mascotas/releases/tag/v1.0.0)

Para generar el instalable desde el código, activa el entorno virtual y ejecuta `flet build apk` desde `mobile/` con el JDK y el SDK configurados. El artefacto local queda en `mobile/build/apk/`.

## Consultas sin conexión y sincronización

Inicia sesión con conexión y abre las pantallas y filtros que quieras consultar más tarde. SQLite guarda las respuestas válidas por cuenta, rol y consulta. En modo avión puedes volver a abrir la aplicación con una sesión previamente validada y consultar la copia guardada. El tablero indica el estado de red y la hora de la última sincronización. Una consulta nueva requiere red si todavía carece de copia.

Al volver la conexión, la app revalida la sesión y actualiza las lecturas guardadas. Si una consulta falla, conserva la última copia válida. Las operaciones de escritura requieren conexión. Los cambios confirmados por la web o el APK se reflejan en el otro cliente al consultar los datos del servidor.

## Ejecución simultánea en Windows y el Motorola

Usa dos procesos Python independientes con directorio de trabajo `mobile/`. La ejecución directa mantiene cada cliente en su propio proceso durante la demostración. Conserva cada terminal abierta mientras uses su aplicación.

**Escritorio, desde una terminal nueva sin las variables del servidor web.**

```powershell
& .\.venv\Scripts\python.exe -B main.py
```

**Motorola Moto G9 Plus, desde otra terminal.** Conecta el teléfono por USB, desbloquéalo y autoriza la depuración si Android la solicita. Usa el ADB del SDK de Android que ya esté instalado.

```powershell
$adbMoto = "$env:LOCALAPPDATA\Android\Sdk\platform-tools\adb.exe"
& $adbMoto devices -l
& $adbMoto reverse tcp:8560 tcp:8560
$env:FLET_FORCE_WEB_SERVER = 'true'
$env:FLET_SERVER_IP = '127.0.0.1'
$env:FLET_SERVER_PORT = '8560'
$env:FLET_WEB_APP_PATH = 'mobile/main.py'
& .\.venv\Scripts\python.exe -B main.py
```

Abre `http://127.0.0.1:8560/mobile/main.py/` en Chrome del teléfono. También puedes abrirlo desde una tercera terminal de Windows.

```powershell
$adbMoto = "$env:LOCALAPPDATA\Android\Sdk\platform-tools\adb.exe"
& $adbMoto shell am start -a android.intent.action.VIEW -d 'http://127.0.0.1:8560/mobile/main.py/' -p com.android.chrome
```

Se comprobó esta ejecución con Windows y Chrome del Moto G9 Plus físico al mismo tiempo. La prueba de Chrome cubrió ambos temas, sincronización con Breeze, reapertura de Chrome y cierre de sesión. Scrcpy es opcional y se usó para visualizar y controlar el teléfono durante la grabación. Para quitar el reenvío al terminar, usa `adb reverse --remove tcp:8560` con el mismo ADB del SDK.

## Sesión

El inicio de sesión utiliza `POST /login`. Secure Storage guarda solo el
token. En Windows usa el almacenamiento del cliente de escritorio. La prueba
en Chrome se evalúa con el almacenamiento del navegador para ese origen. Al cerrar sesión,
`POST /logout` debe confirmar la revocación antes de descartar la sesión.
Al cerrar sesión también se elimina la copia SQLite de esa cuenta. Un `401` muestra el aviso de sesión vencida, borra el token y devuelve al formulario. Si vuelves a autenticar la misma cuenta, la aplicación recupera la pantalla y sus filtros. Cada cuenta tiene su propio contexto. Los errores temporales conservan la sesión guardada y ofrecen reintentar. Las credenciales se ingresan directamente en el formulario.

## Reportes Excel y PDF

En **Historial**, elige un producto, tipo de movimiento o rango de fechas. Usa **Exportar Excel** o **Exportar PDF** y guarda el archivo en **Descargas** con el selector de Android. La exportación requiere conexión para consultar todos los resultados del filtro. Excel incluye las hojas **Indicadores** e **Historial**. El PDF incluye el filtro aplicado, el historial y los indicadores. Abre el archivo con un visor compatible con el formato.

## Estructura modular

| Ruta | Responsabilidad |
|---|---|
| `main.py` | Punto de entrada y transición entre inicio de sesión y dashboard. |
| `config.py` | Configuración general y URL base de la API. |
| `models.py` | Modelos de datos de las entidades de la API. |
| `validators.py` | Validaciones locales de formularios. |
| `services/api_client.py` | Cliente HTTP centralizado. |
| `services/` | Servicios de autenticación, productos, categorías, movimientos, resumen y recursos de mascotas. |
| `ui/components.py` | Controles reutilizables. |
| `ui/screens/` | Pantallas de inicio de sesión, dashboard, productos, categorías, historial e inventario. |

La aplicación adapta MVC a Flet. `models.py` describe las entidades. Las
pantallas de `ui/screens/` componen las vistas y gestionan sus eventos.
`SessionNavigation` coordina la sesión y las transiciones. Los servicios
concentran el acceso a datos a través de `ApiClient` y `validators.py` aplica
las validaciones de los formularios.

## Funcionalidades

La autenticación, la navegación, Productos y Categorías se pueden verificar
con pruebas simuladas mediante `python -m unittest discover -s tests -v` desde
`mobile/`. Productos usa los filtros y la paginación de Laravel. Ambos roles
pueden consultar registros. El administrador puede crear, editar y eliminar
previa confirmación. La creación admite existencias iniciales opcionales y la
edición solo envía existencias si cambiaron. Laravel registra los movimientos
correspondientes. El precio se ingresa con punto decimal y se conserva como
decimal exacto.

Categorías busca por nombre, descripción y tipo de mascota sobre todas las
páginas recuperadas de la API. La búsqueda y la paginación de los resultados
son locales. El administrador puede gestionar categorías previa confirmación.
Ambos roles pueden abrir sus productos asociados y ver la distribución del
catálogo. El PieChart cuenta productos de todas las páginas del endpoint y la
leyenda incluye las categorías con cero productos.

Productos vuelve a consultar las categorías y actualiza sus filtros y opciones
al abrirse. Si no hay categorías, la creación de productos se deshabilita.
Productos, Categorías y la sincronización web con Flet se comprobaron en
Windows contra la API en la etapa 8.4.1.

### Inventario e Historial

Inventario consulta los productos de Laravel y muestra las existencias del
producto seleccionado. Se puede abrir desde el menú o desde el detalle de un
producto. Ambos roles pueden registrar una entrada o salida y fijar el stock
absoluto. Cada escritura requiere confirmación. Con stock confirmado igual a
cero aparece el aviso «Agotado». Laravel calcula y valida los efectos sobre el
stock y devuelve el motivo si una operación dejaría existencias negativas.

Historial muestra los movimientos en una tabla. Filtra en la API por producto,
tipo y rango de fechas inclusivo seleccionado con DatePicker. La API pagina
los resultados y las columnas ordenan la página visible. Al seleccionar el ID
se abre el detalle. El administrador puede editar o eliminar movimientos
previa confirmación. Laravel conserva el nombre de un producto eliminado en
el movimiento histórico e impide editar ese movimiento.

Después de una escritura la vista activa vuelve a consultar los datos de
Laravel. Las vistas relacionadas se vuelven a consultar al abrirse, conservan
los filtros aplicables y recuperan el detalle del producto si estaba abierto.
El botón «Reintentar consulta» vuelve a ejecutar únicamente una lectura.

Inventario e Historial se verificaron en Windows con la API de producción,
incluidos los ajustes, el rechazo por existencias insuficientes y la edición
y eliminación de movimientos. El catálogo temporal se retiró al finalizar.

### Dashboard y recursos de mascotas

El Dashboard muestra los totales de `GET /resumen` y los últimos cinco
movimientos registrados por Laravel. El gráfico de barras compara las
unidades de entrada y salida de los tres últimos meses calendario, incluido
el actual hasta la fecha UTC. La línea muestra el balance neto mensual
(entradas menos salidas). Ambos gráficos recorren las páginas del historial
de ese intervalo. Si el intervalo está vacío, se muestra un aviso.

Al volver al Dashboard desde otro módulo se consultan nuevamente los
indicadores, los gráficos y los últimos movimientos. Cada sección informa
de sus errores y permite reintentar su consulta de forma independiente.

Recursos de mascotas muestra las razas y subrazas de Dog CEO y el
identificador y las etiquetas de CATAAS que devuelve
`GET /recursos-mascotas`. El cliente consulta el endpoint de Laravel.
Cuando un proveedor falla, los datos del otro siguen disponibles.

El botón de tema, junto al menú, alterna entre claro y oscuro. Los avisos de
éxito, advertencia y error usan colores e iconos consistentes en ambos temas.

## Verificación

En Windows, Flet y Laravel coincidieron para el lote de producción
`DEMO-AE090D`. La verificación encontró cinco categorías, diez productos,
87 unidades y doce movimientos. En diciembre se registraron 101 unidades de
entrada y 14 de salida. La salida #21 retiró cinco unidades del producto #12
sin duplicarse. El lote se conserva para la revisión y el video.

En el cliente Windows se verificaron ambos roles, la restauración de sesión
y la revocación del token. La auditoría aprobó las 145 pruebas de Flet y
`pip check`. Las pruebas cubren meses múltiples, el cruce de año, los errores
controlados y la actualización de listas y gráficos.

```powershell
& .\.venv\Scripts\python.exe -m unittest discover -s tests -v
& .\.venv\Scripts\python.exe -m pip check
```

## Entrega de Desempeño

- [Matriz de cumplimiento D01–D52](docs/MATRIZ_DESEMPENO.md)
- [Video final de Desempeño en Vidyard](https://share.vidyard.com/watch/5mRv4wFYxeUuhqXva3iPif)
- [Descargar presentación PowerPoint](docs/Presentacion_Desempeno.pptx?raw=true)
- [Evidencias y ficha de entrega](docs/ENTREGA_DESEMPENO.md)
