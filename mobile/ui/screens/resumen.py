"""Indicadores, actividad, últimos movimientos y recursos del Dashboard."""

import asyncio
from collections.abc import Awaitable, Callable

import flet as ft
import flet_charts as charts

from models import Movimiento, RecursosMascotas, ResumenInventario
from services.api_client import ApiError, ApiHttpError
from services.recursos_mascotas_service import RecursosMascotasService
from services.resumen_service import ActividadMensual, ResumenService
from ui.components import StatusMessage, notice, session_error_message
from ui.styles import empty_panel, empty_text, icon_tile, section_title, surface

_MONTHS = ("ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic")


class _Consulta[T]:
    def __init__(
        self, page: ft.Page, title: str, icon: ft.Icons, fetch: Callable[[], Awaitable[T]],
        render: Callable[[T], list[ft.Control]], handle_error: Callable[[Exception], Awaitable[bool]],
        *, boxed: bool = True,
    ) -> None:
        self._page = page
        self._fetch = fetch
        self._render = render
        self._handle_error = handle_error
        self.busy = False
        self.status = StatusMessage()
        self.result = ft.Column(horizontal_alignment=ft.CrossAxisAlignment.STRETCH)
        self.retry = ft.TextButton("Reintentar consulta", on_click=self.load, visible=False)
        content = ft.Column([
            section_title(title, icon),
            self.status.control, self.result, self.retry,
        ], spacing=12, horizontal_alignment=ft.CrossAxisAlignment.STRETCH)
        self.control = surface(content, padding=14) if boxed else content

    def clear_for_reload(self) -> None:
        self.result.controls = []
        self.retry.visible = False
        self.status.show("Consultando…", busy=True)

    async def load(self, _event: ft.Event | None = None) -> None:
        if self.busy:
            return
        self.busy = True
        self.clear_for_reload()
        self._page.update()
        try:
            self.result.controls = self._render(await self._fetch())
            self.status.show()
        except ApiError as error:
            if await self._handle_error(error):
                self.status.show()
            else:
                self.status.show(session_error_message(error), error=True)
                self.retry.visible = not isinstance(error, ApiHttpError) or error.status not in (403, 404)
        finally:
            self.busy = False
            self._page.update()


class ResumenScreen:
    def __init__(
        self, page: ft.Page, resumen: ResumenService, recursos: RecursosMascotasService,
        handle_session_error: Callable[[Exception], Awaitable[bool]],
    ) -> None:
        self._handle_session_error = handle_session_error
        self._session_expired = False
        self._resumen = _Consulta(
            page, "Indicadores de inventario", ft.Icons.PETS, resumen.consultar, _indicadores, self._error,
            boxed=False,
        )
        self._actividad = _Consulta(
            page, "Actividad mensual", ft.Icons.BAR_CHART, resumen.actividad, self._show_activity, self._error,
        )
        self._ultimos = _Consulta(
            page, "Últimos movimientos", ft.Icons.HISTORY, resumen.ultimos_movimientos, _ultimos, self._error,
        )
        self._recursos = _Consulta(
            page, "Recursos de mascotas", ft.Icons.PETS, recursos.consultar, self._show_resources, self._error,
        )
        self._sections = (self._resumen, self._actividad, self._ultimos, self._recursos)
        self._resources_requested = False
        self._activity_columns(has_data=False)
        self.control = ft.ResponsiveRow([panel.control for panel in self._sections], spacing=14, run_spacing=14)

    @property
    def busy(self) -> bool:
        return any(section.busy for section in self._sections)

    def prepare(self) -> None:
        self._activity_columns(has_data=False)
        for panel in self._sections[:3]:
            panel.clear_for_reload()

    def _activity_columns(self, *, has_data: bool) -> None:
        columns = 12 if has_data else {"xs": 12, "md": 6}
        self._actividad.control.col = self._ultimos.control.col = columns

    def _show_activity(self, actividad: tuple[ActividadMensual, ...]) -> list[ft.Control]:
        self._activity_columns(has_data=bool(actividad))
        return _graficos(actividad)

    async def load(self) -> None:
        sections = self._sections[:3] if self._resources_requested else self._sections
        self._resources_requested = True
        await asyncio.gather(*(panel.load() for panel in sections))

    async def _error(self, error: Exception) -> bool:
        if not isinstance(error, ApiHttpError) or error.status != 401:
            return False
        if not self._session_expired:
            self._session_expired = True
            await self._handle_session_error(error)
        return True

    def _show_resources(self, recursos: RecursosMascotas) -> list[ft.Control]:
        controles = _recursos_publicos(recursos)
        self._recursos.retry.visible = bool(recursos.errores)
        return controles


def _indicadores(resumen: ResumenInventario) -> list[ft.Control]:
    primary, amber = ft.Colors.PRIMARY, ft.Colors.TERTIARY
    filas = (
        ("Productos", "Productos", resumen.total_productos, ft.Icons.INVENTORY_2_OUTLINED, primary),
        ("Categorías", "Categorías", resumen.total_categorias, ft.Icons.GRID_VIEW, ft.Colors.ON_SECONDARY_FIXED),
        ("Disponibles", "Productos disponibles", resumen.productos_disponibles, ft.Icons.CHECK_CIRCLE_OUTLINE, primary),
        ("Agotados", "Productos agotados", resumen.productos_agotados, ft.Icons.WARNING_AMBER_ROUNDED, amber),
        ("Existencias", "Unidades en existencias", resumen.total_unidades, ft.Icons.WAREHOUSE_OUTLINED, ft.Colors.BLUE_600),
        ("Valor del inventario", "Valor del inventario", format(resumen.valor_total_inventario, ".2f"),
         ft.Icons.ACCOUNT_BALANCE_WALLET_OUTLINED, primary),
        ("Entradas", "Movimientos de entrada", resumen.total_movimientos_entrada, ft.Icons.ARROW_DOWNWARD, primary),
        ("Salidas", "Movimientos de salida", resumen.total_movimientos_salida, ft.Icons.ARROW_UPWARD, ft.Colors.ON_TERTIARY_FIXED),
    )

    def tarjeta(etiqueta: str, accesible: str, valor: int | str, icono: ft.Icons, color: ft.Colors) -> ft.Container:
        texto = f"$ {valor}" if isinstance(valor, str) else str(valor)
        icon = icon_tile(icono, size=38, color=color, bgcolor=ft.Colors.with_opacity(0.14, color))
        nombre = ft.Text(etiqueta, size=14, weight=ft.FontWeight.W_600, color=ft.Colors.ON_SURFACE)
        numero = ft.Text(texto, size=min(25, 220 / len(texto)), weight=ft.FontWeight.W_700)
        if len(texto) > 9:
            nombre.expand = True
            contenido = ft.Column([ft.Row([icon, nombre], spacing=8), numero], spacing=2)
        else:
            contenido = ft.Row([
                icon,
                ft.Container(width=1, height=36, bgcolor=ft.Colors.OUTLINE_VARIANT),
                ft.Column([nombre, numero], expand=True, spacing=2, alignment=ft.MainAxisAlignment.CENTER),
            ], spacing=7)
        return surface(
            ft.Semantics(
                label=f"{accesible}: {valor}", exclude_semantics=True,
                content=ft.Container(contenido, height=66, alignment=ft.Alignment.CENTER_LEFT),
            ),
            col={"xs": 12, "sm": 6, "md": 4, "lg": 3}, padding=12,
        )

    return [ft.ResponsiveRow(
        [tarjeta(*fila) for fila in filas],
        breakpoints={"xs": 0, "sm": 350, "md": 640, "lg": 740}, spacing=11, run_spacing=11,
    )]


def _graficos(actividad: tuple[ActividadMensual, ...]) -> list[ft.Control]:
    if not actividad:
        return [empty_panel("No hay movimientos en los tres meses consultados.", ft.Icons.BAR_CHART)]

    def eje_meses(inicio: int) -> charts.ChartAxis:
        return charts.ChartAxis(show_labels=True, label_size=30, label_spacing=1, labels=[
            charts.ChartAxisLabel(value=posicion + inicio, label=ft.Text(f"{_MONTHS[item.mes.month - 1]} {item.mes.year}", size=10))
            for posicion, item in enumerate(actividad)
        ])

    entradas, salidas = ft.Colors.SECONDARY, ft.Colors.TERTIARY
    maximo_barras = max(max(item.entradas, item.salidas) for item in actividad)
    barras = charts.BarChart(
        groups=[
            charts.BarChartGroup(x=posicion, rods=[
                charts.BarChartRod(to_y=item.entradas, width=14, color=entradas, tooltip=f"Entradas: {item.entradas}"),
                charts.BarChartRod(to_y=item.salidas, width=14, color=salidas, tooltip=f"Salidas: {item.salidas}"),
            ])
            for posicion, item in enumerate(actividad)
        ],
        min_y=0,
        max_y=maximo_barras + max(1, maximo_barras * 0.1),
        left_axis=charts.ChartAxis(label_size=48, show_max=False),
        bottom_axis=eje_meses(0),
        height=190,
    )
    balances = [item.balance for item in actividad]
    minimo, maximo = min(0, *balances), max(0, *balances)
    margen = max(1, (maximo - minimo) * 0.1)
    linea = charts.LineChart(
        data_series=[charts.LineChartData(
            points=[
                charts.LineChartDataPoint(x=posicion, y=item.balance, tooltip=f"Balance: {item.balance}")
                for posicion, item in enumerate(actividad, start=1)
            ],
            color=ft.Colors.PRIMARY, stroke_width=3,
        )],
        min_x=0, max_x=len(actividad) + 1,
        min_y=minimo - margen, max_y=maximo + margen,
        baseline_y=0,
        left_axis=charts.ChartAxis(label_size=48, show_min=False, show_max=False),
        bottom_axis=eje_meses(1),
        height=190,
    )
    def panel(title: str, chart: ft.Control, leyenda: list[ft.Control]) -> ft.Container:
        return surface(ft.Column([
            ft.Text(title, weight=ft.FontWeight.W_600),
            ft.Row(leyenda, spacing=8, wrap=True),
            chart,
        ], spacing=12, horizontal_alignment=ft.CrossAxisAlignment.STRETCH),
            col={"xs": 12, "md": 6}, padding=14)

    return [ft.ResponsiveRow([
        panel("Entradas y salidas por mes (unidades)", barras, [
            ft.Icon(ft.Icons.SQUARE, size=10, color=entradas), ft.Text("Entradas", size=12),
            ft.Icon(ft.Icons.SQUARE, size=10, color=salidas), ft.Text("Salidas", size=12),
        ]),
        panel("Balance neto por mes (unidades)", linea, [
            ft.Icon(ft.Icons.SHOW_CHART, size=15, color=ft.Colors.PRIMARY), ft.Text("Balance", size=12),
        ]),
    ], spacing=12, run_spacing=12)]


def _ultimos(movimientos: tuple[Movimiento, ...]) -> list[ft.Control]:
    if not movimientos:
        return [empty_panel("Todavía no hay movimientos de inventario.", ft.Icons.RECEIPT_LONG_OUTLINED)]
    return [
        notice(
            f"#{item.id} · {item.producto_nombre} · {item.tipo.capitalize()} de {item.cantidad}"
            + (f" · {item.created_at.date().isoformat()}" if item.created_at else ""),
            ft.Icons.ARROW_DOWNWARD if item.tipo == "entrada" else ft.Icons.ARROW_UPWARD,
            ft.Colors.ON_SURFACE,
        )
        for item in movimientos
    ]


def _recursos_publicos(recursos: RecursosMascotas) -> list[ft.Control]:
    aviso = ft.Icons.WARNING_AMBER_ROUNDED
    perros = [section_title("Dog CEO · Razas", ft.Icons.PETS)]
    if recursos.razas is None:
        perros.append(notice(recursos.errores["dog_ceo"], aviso, ft.Colors.TERTIARY))
    elif recursos.razas:
        lineas = [
            raza.nombre + (f" · {', '.join(raza.subrazas)}" if raza.subrazas else "") for raza in recursos.razas
        ]
        lista = ft.Text("\n".join(lineas))
        perros.append(lista if len(lineas) <= 4 else ft.Column([lista], height=144, scroll=ft.ScrollMode.AUTO))
    else:
        perros.append(empty_text("No se recibieron razas.", ft.Icons.LIST_ALT))

    gatos = [section_title("CATAAS · Información del gato", ft.Icons.INFO_OUTLINE)]
    if recursos.gato is None:
        gatos.append(notice(recursos.errores["cataas"], aviso, ft.Colors.TERTIARY))
    else:
        gatos.append(ft.Text(f"ID: {recursos.gato.id}"))
        etiquetas = ", ".join(recursos.gato.etiquetas)
        gatos.append(ft.Text(f"Etiquetas: {etiquetas}" if etiquetas else "Sin etiquetas."))
    return [ft.ResponsiveRow([
        surface(ft.Column(proveedor, spacing=10), col={"xs": 12, "md": 6}, padding=12)
        for proveedor in (perros, gatos)
    ], spacing=12, run_spacing=12)]
