# Tienda de Mascotas móvil

Aplicación Flet del instrumento Desempeño. Consume la API REST v1 del
proyecto Laravel para trabajar con los mismos registros que la interfaz web.

## Entorno local

Se utiliza Python 3.13.5 de 64 bits y Flet 1.1.4. Las dependencias directas de
ejecución están en `requirements.txt`. Los extras `cli` y `desktop` de Flet
1.1.4 se usan para ejecutar la aplicación durante el desarrollo en Windows.

Desde `mobile/` en PowerShell, usa el entorno existente o créalo si todavía
no existe. Sustituye la ruta del intérprete si Python 3.13.5 está instalado
en otro lugar.

```powershell
$pythonFlet = "$env:APPDATA\uv\python\cpython-3.13.5-windows-x86_64-none\python.exe"
if (-not (Test-Path -LiteralPath .\.venv\Scripts\python.exe)) {
    & $pythonFlet -m venv .\.venv
}
& .\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pip install "flet[cli,desktop]==1.1.4"
python -m pip check
```

Para iniciar la ventana, usa la CLI del entorno virtual desde `mobile/`.

```powershell
& .\.venv\Scripts\flet.exe run main.py
```

En el primer arranque, Flet puede descargar su cliente gráfico de escritorio
si aún no está en la caché local.

## Configuración de la API

`API_BASE_URL` en `config.py` define la URL base de producción. La primera
apertura sin sesión muestra el formulario. Si hay un token guardado, la
aplicación verifica su vigencia con `GET /me` antes de mostrar el dashboard.

## Probar en Chrome del Motorola por USB

Conecta el teléfono, desbloquéalo y acepta la depuración USB si Android la
solicita. Desde `mobile/` en PowerShell, usa ADB del SDK de Android y el
entorno virtual de Flet. Si preparas un entorno nuevo, añade el soporte web
con `python -m pip install "flet[web]==1.1.4"`.

```powershell
& "$env:LOCALAPPDATA\Android\Sdk\platform-tools\adb.exe" reverse tcp:8560 tcp:8560
$env:PYTHONIOENCODING = 'utf-8'
& .\.venv\Scripts\flet.exe run --android --host 127.0.0.1 --port 8560 main.py
```

Abre `http://127.0.0.1:8560/mobile/main.py/` en Chrome del teléfono.
Python se ejecuta en el computador y Chrome muestra la aplicación por USB.
Al terminar, cierra la sesión de evaluación, detén Flet con Ctrl+C y retira
el reenvío con `adb reverse --remove tcp:8560` usando el mismo ADB del SDK.

En Chrome del Moto G9 Plus con Android 11 se verificaron el acceso de
administrador, los temas claro y oscuro, la sincronización con Breeze y la
restauración del Dashboard después de cerrar Chrome completamente. Al
cerrar sesión, Flet mostró el formulario de acceso tras la confirmación del
servidor. La [matriz](docs/MATRIZ_DESEMPENO.md) registra los IDs de prueba.
El instrumento solicita repositorio, video y presentación.

## Sesión

El inicio de sesión utiliza `POST /login`. Secure Storage guarda solo el
token. En Windows usa el almacenamiento del cliente de escritorio. La prueba
en Chrome se evalúa con el almacenamiento del navegador para ese origen. Al cerrar sesión,
`POST /logout` debe confirmar la revocación antes de descartar la sesión.
Una respuesta 401 en una sesión autenticada también lleva al login y limpia
el token. Los errores temporales conservan la sesión guardada y ofrecen
reintentar. Las credenciales se ingresan directamente en el formulario.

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
- [Guion de video](docs/GUION_VIDEO_DESEMPENO.md)
- [Presentación PowerPoint](docs/Presentacion_Desempeno.pptx)
- [Evidencias y plan de publicación](docs/ENTREGA_DESEMPENO.md)
