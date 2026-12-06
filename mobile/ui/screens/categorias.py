"""Clasificación del catálogo y visualización de productos agrupados."""

from collections.abc import Awaitable, Callable

import flet as ft
import flet_charts as fch

from models import Categoria
from services.api_client import ApiError, ApiHttpError
from services.categorias_service import CategoriasService
from services.productos_service import ProductosService
from ui.components import StatusMessage, SuccessMessage, session_error_message
from ui.styles import confirmation_dialog, form_actions, form_fields, section_title, surface, table_frame
from validators import validate_categoria

PAGE_SIZE = 10
CHART_COLORS = (
    ft.Colors.PRIMARY, ft.Colors.TEAL_500, ft.Colors.TERTIARY,
    ft.Colors.PURPLE_500, ft.Colors.PINK_600, ft.Colors.BLUE_600,
)


class CategoriasScreen:
    def __init__(
        self,
        page: ft.Page,
        categorias: CategoriasService,
        productos: ProductosService,
        gestionar: bool,
        handle_session_error: Callable[[Exception], Awaitable[bool]],
        abrir_productos: Callable[[int], Awaitable[None]],
    ) -> None:
        self._page = page
        self._service = categorias
        self._productos = productos
        self._gestionar = gestionar
        self._handle_session_error = handle_session_error
        self._abrir_productos = abrir_productos
        self._catalogo: tuple[Categoria, ...] = ()
        self._actual = self._ultima = 1
        self._query = ""
        self._loaded = False
        self.busy = False
        self._dialog: ft.AlertDialog | None = None
        self.fields: dict[str, ft.TextField] = {}
        self._retry_action: Callable[[], Awaitable[None]] | None = None

        self.status = StatusMessage()
        self.success = SuccessMessage()
        self.resultado = self.success.text
        self.retry_button = ft.TextButton("Reintentar consulta", on_click=self.retry, visible=False)
        self.search = ft.TextField(label="Buscar categorías", prefix_icon=ft.Icons.SEARCH, on_submit=self.buscar)
        self.create_button = ft.Button("Crear categoría", icon=ft.Icons.ADD, on_click=self.open_create, visible=gestionar)
        self.table = ft.DataTable(
            columns=[ft.DataColumn(ft.Text(label)) for label in ("Nombre", "Descripción", "Tipo de mascota")],
            column_spacing=16,
        )
        self.table_row = table_frame(self.table)
        self.empty = ft.Text(visible=False, color=ft.Colors.ON_SURFACE_VARIANT)
        self.previous_button = ft.TextButton("Anterior", on_click=self.previous, disabled=True)
        self.next_button = ft.TextButton("Siguiente", on_click=self.next, disabled=True)
        self.page_label = ft.Text()

        self.chart = fch.PieChart(width=210, height=200, center_space_radius=28, visible=False)
        self.chart_legend = ft.Column(spacing=6)
        self.chart_status = StatusMessage()
        self.chart_retry = ft.TextButton("Reintentar gráfico", on_click=self.retry_chart, visible=False)
        self._distribution = ft.Column([
            section_title("Productos por categoría", ft.Icons.PIE_CHART_OUTLINE),
            self.chart_status.control,
            self.chart_retry,
            ft.Row([self.chart], alignment=ft.MainAxisAlignment.CENTER),
            self.chart_legend,
        ])
        self._list = ft.ResponsiveRow([
            ft.Column([
                self.search,
                ft.Row([ft.Button("Buscar", icon=ft.Icons.SEARCH, on_click=self.buscar), self.create_button], wrap=True),
                ft.Row([self.previous_button, self.page_label, self.next_button], wrap=True),
                self.empty, self.table_row,
            ], spacing=12, horizontal_alignment=ft.CrossAxisAlignment.STRETCH, col={"xs": 12, "lg": 7}),
            surface(self._distribution, col={"xs": 12, "lg": 5}, padding=12),
        ], spacing=16, run_spacing=14)
        self.body = ft.Column([self._list], spacing=12, horizontal_alignment=ft.CrossAxisAlignment.STRETCH)
        self.control = ft.Column([
            section_title("Categorías", ft.Icons.CATEGORY_OUTLINED, large=True),
            self.status.control, self.success.control, self.retry_button, surface(self.body),
        ], spacing=14, horizontal_alignment=ft.CrossAxisAlignment.STRETCH)

    async def load(self) -> None:
        await self._run(self._load_catalog, "Cargando categorías…", retry=self.load)

    async def _load_catalog(self) -> None:
        self._catalogo = await self._service.opciones()
        self._loaded = True
        self._show_list()
        await self._load_chart()

    def _show_list(self) -> None:
        self.fields = {}
        self.body.controls = [self._list]
        self._redraw_list()

    def _redraw_list(self) -> None:
        records = [
            item for item in self._catalogo
            if any(self._query in value.casefold() for value in (
                item.nombre, item.descripcion or "", item.tipo_mascota,
            ))
        ]
        self._ultima = max(1, (len(records) + PAGE_SIZE - 1) // PAGE_SIZE)
        self._actual = min(self._actual, self._ultima)
        start = (self._actual - 1) * PAGE_SIZE
        self.table.rows = [self._row(item) for item in records[start:start + PAGE_SIZE]]
        self.table_row.visible = bool(records)
        self.empty.visible = self._loaded and not records
        self.empty.value = "No hay coincidencias." if self._query else "No hay categorías para mostrar."
        self.previous_button.disabled = self._actual <= 1
        self.next_button.disabled = self._actual >= self._ultima
        self.page_label.value = f"Página {self._actual} de {self._ultima}" if self._loaded else ""

    def _row(self, categoria: Categoria) -> ft.DataRow:
        async def abrir(_event: ft.Event) -> None:
            await self.details(categoria.id)

        return ft.DataRow(cells=[
            ft.DataCell(ft.TextButton(categoria.nombre, on_click=abrir)),
            ft.DataCell(ft.Text(categoria.descripcion or "—", width=145, max_lines=2, overflow=ft.TextOverflow.ELLIPSIS)),
            ft.DataCell(ft.Text(categoria.tipo_mascota)),
        ])

    async def buscar(self, _event: ft.Event | None = None) -> None:
        if not self.busy and self._loaded:
            self._query = (self.search.value or "").strip().casefold()
            self._actual = 1
            self._redraw_list()
            self._page.update()

    async def previous(self, _event: ft.Event | None = None) -> None:
        if not self.busy and self._actual > 1:
            self._actual -= 1
            self._redraw_list()
            self._page.update()

    async def next(self, _event: ft.Event | None = None) -> None:
        if not self.busy and self._actual < self._ultima:
            self._actual += 1
            self._redraw_list()
            self._page.update()

    async def _load_chart(self) -> None:
        self.chart.visible = self.chart_retry.visible = False
        self.chart.sections = []
        self.chart_legend.controls = []
        self.chart_status.show("Consultando distribución…", busy=True)
        self._page.update()
        try:
            counts = await self._service.distribucion(self._catalogo, self._productos)
        except ApiError as error:
            self.chart_status.show()
            if not await self._handle_session_error(error):
                self.chart_status.show(session_error_message(error), error=True)
                self.chart_retry.visible = not isinstance(error, ApiHttpError) or error.status != 403
            return

        self.chart_status.show()
        if not counts:
            self.chart_status.show("No hay categorías para agrupar.")
            return
        for index, item in enumerate(self._catalogo):
            count = counts[item.id]
            color = CHART_COLORS[index % len(CHART_COLORS)]
            if count:
                self.chart.sections.append(fch.PieChartSection(value=count, color=color, radius=65))
            self.chart_legend.controls.append(ft.Row([
                ft.Container(width=10, height=10, bgcolor=color) if count else ft.Container(width=10),
                ft.Text(f"{item.nombre}: {count}", expand=True),
            ]))
        self.chart.visible = bool(self.chart.sections)
        if not self.chart.visible:
            self.chart_status.show("No hay productos para graficar.")

    async def retry_chart(self, _event: ft.Event | None = None) -> None:
        await self._run(self._load_chart, "Cargando gráfico…")

    async def details(self, identifier: int) -> None:
        async def operation() -> None:
            item = await self._service.consultar(identifier)
            actions = [ft.TextButton("Volver al listado", on_click=self.back)]
            actions.append(ft.Button("Ver productos", on_click=lambda _: self._abrir_productos(item.id)))
            if self._gestionar:
                actions.extend([
                    ft.TextButton("Editar", on_click=lambda _: self.open_form(item)),
                    ft.TextButton("Eliminar", on_click=lambda _: self.confirm_delete(item)),
                ])
            self.fields = {}
            self.body.controls = [
                ft.Text(item.nombre, theme_style=ft.TextThemeStyle.TITLE_LARGE, weight=ft.FontWeight.W_700),
                ft.Text(f"ID: {item.id}"),
                ft.Text(f"Tipo de mascota: {item.tipo_mascota}"),
                ft.Text(item.descripcion or "Sin descripción."),
                ft.Row(actions, wrap=True),
            ]

        await self._run(operation, "Cargando detalle…", retry=lambda: self.details(identifier))

    async def back(self, _event: ft.Event | None = None) -> None:
        if self.busy:
            return
        self._show_list()
        self.status.show()
        self.retry_button.visible = False
        self._page.update()

    async def open_create(self, _event: ft.Event | None = None) -> None:
        await self.open_form()

    async def open_form(self, item: Categoria | None = None) -> None:
        if not self._gestionar or self.busy:
            return
        self.status.show()
        self.retry_button.visible = False
        self.success.show()
        self.fields = {
            "nombre": ft.TextField(label="Nombre", value=item.nombre if item else "", error_max_lines=3),
            "descripcion": ft.TextField(
                label="Descripción (opcional)", value=(item.descripcion or "") if item else "",
                multiline=True, min_lines=3, max_lines=6, error_max_lines=3,
            ),
            "tipo_mascota": ft.TextField(
                label="Tipo de mascota", value=item.tipo_mascota if item else "", error_max_lines=3,
            ),
        }
        self.body.controls = [
            ft.Text("Editar categoría" if item else "Crear categoría", theme_style=ft.TextThemeStyle.TITLE_LARGE),
            form_fields([
                self.fields["nombre"], self.fields["tipo_mascota"], self.fields["descripcion"],
            ], wide=(self.fields["descripcion"],)),
            form_actions(
                ft.TextButton("Cancelar", on_click=self.back),
                ft.FilledButton("Guardar", on_click=lambda _: self.prepare_save(item)),
            ),
        ]
        self._page.update()

    async def prepare_save(self, item: Categoria | None = None) -> None:
        if not self._gestionar or self.busy or not self.fields:
            return
        data, errors = validate_categoria({name: control.value for name, control in self.fields.items()})
        self._show_errors(errors)
        self._page.update()
        if errors:
            return
        if item is None:
            self._confirm("Confirmar creación", f"¿Crear «{data['nombre']}»?",
                          lambda: self._service.crear(data), "Categoría creada.")
        else:
            self._confirm("Confirmar edición", f"¿Guardar cambios en «{item.nombre}»?",
                          lambda: self._service.editar(item.id, data), "Categoría actualizada.")

    async def confirm_delete(self, item: Categoria) -> None:
        self._confirm("Confirmar eliminación", f"¿Eliminar «{item.nombre}»?",
                      lambda: self._service.eliminar(item.id), "Categoría eliminada.")

    def _confirm(
        self, title: str, message: str, action: Callable[[], Awaitable[object]], success: str,
    ) -> None:
        if not self._gestionar or self.busy or self._dialog is not None:
            return

        def dismiss(_event: ft.Event | None = None) -> None:
            if self._dialog is dialog:
                self._dialog = None

        async def cancel(_event: ft.Event) -> None:
            if self._dialog is dialog:
                dismiss()
                self._page.pop_dialog()

        async def confirm(_event: ft.Event) -> None:
            if self.busy or self._dialog is not dialog:
                return
            dismiss()
            self._page.pop_dialog()
            await self._run(lambda: self._mutate(action, success), "Guardando operación…")

        dialog = confirmation_dialog(title, message, cancel, confirm, dismiss)
        self._dialog = dialog
        self._page.show_dialog(dialog)

    async def _mutate(self, action: Callable[[], Awaitable[object]], message: str) -> None:
        await action()
        self.success.show(message)
        self._catalogo = ()
        self._loaded = False
        self._show_list()
        self.chart.sections = []
        self.chart_legend.controls = []
        self.chart.visible = self.chart_retry.visible = False
        self.chart_status.show()
        try:
            await self._load_catalog()
        except ApiError as error:
            await self._error(error, self.load)

    async def retry(self, _event: ft.Event | None = None) -> None:
        if self._retry_action is not None:
            await self._retry_action()

    async def _run(
        self, operation: Callable[[], Awaitable[None]], message: str,
        *, retry: Callable[[], Awaitable[None]] | None = None,
    ) -> None:
        if self.busy:
            return
        self.busy = self.body.disabled = True
        self._retry_action = None
        self.retry_button.visible = False
        self.status.show(message, busy=True)
        self._page.update()
        try:
            await operation()
        except ApiError as error:
            await self._error(error, retry)
        finally:
            if self.status.progress.visible:
                self.status.show()
            self.busy = self.body.disabled = False
            self._page.update()

    def _show_errors(self, errors: dict[str, str]) -> None:
        for key, field in self.fields.items():
            field.error = errors.get(key)

    async def _error(self, error: ApiError, retry: Callable[[], Awaitable[None]] | None) -> None:
        if await self._handle_session_error(error):
            return
        message = session_error_message(error)
        if isinstance(error, ApiHttpError):
            if error.status == 422:
                self._show_errors({
                    key: "\n".join(item for item in values if isinstance(item, str))
                    for key, values in error.errors.items() if isinstance(values, list)
                })
            if error.status == 409:
                message = error.body.get("message") if error.body else None
                if not isinstance(message, str) or not message:
                    message = session_error_message(error)
            if error.status in {403, 404}:
                retry = None
        self.status.show(message, error=True)
        self._retry_action = retry
        self.retry_button.visible = retry is not None
