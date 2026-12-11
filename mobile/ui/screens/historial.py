"""Historial paginado de movimientos de inventario."""

from collections.abc import Awaitable, Callable
from dataclasses import replace
from datetime import date, datetime

import flet as ft

from models import Movimiento, Pagina, Producto, User
from services.api_client import ApiError, ApiHttpError
from services.movimientos_service import FiltrosMovimiento, MovimientosService
from services.productos_service import ProductosService
from services.reportes_service import FormatoReporte, ReporteError, ReportesService
from ui.components import FormularioMovimiento, InventoryPanel, opciones_movimiento, opciones_productos, show_field_errors
from ui.styles import empty_text, form_actions, table_frame
from validators import validate_rango_fechas


COLUMNS = ("ID", "Producto", "Tipo", "Cantidad", "Motivo", "Fecha", "Responsable")


def _fecha_texto(fecha: datetime | None) -> str:
    return fecha.isoformat(sep=" ", timespec="seconds") if fecha else "—"


def _sort_key(movimiento: Movimiento, column: int) -> int | float | str:
    return (
        movimiento.id, movimiento.producto_nombre.casefold(), movimiento.tipo, movimiento.cantidad,
        movimiento.motivo.casefold(),
        movimiento.created_at.timestamp() if movimiento.created_at else float("-inf"),
        movimiento.responsable.casefold(),
    )[column]


class HistorialScreen(InventoryPanel):
    def __init__(
        self, page: ft.Page, productos: ProductosService, movimientos: MovimientosService, gestionar: bool,
        handle_session_error: Callable[[Exception], Awaitable[bool]], invalidate: Callable[[], None],
        *, reportes: ReportesService | None = None, usuario_actual: Callable[[], User | None] | None = None,
    ) -> None:
        super().__init__(page, "Historial", handle_session_error, icon=ft.Icons.HISTORY)
        self._productos = productos
        self._movimientos = movimientos
        self._gestionar = gestionar
        self._invalidate = invalidate
        self._reportes = reportes
        self._usuario_actual = usuario_actual
        self._selector_archivo = ft.FilePicker() if reportes is not None else None
        self._opciones: tuple[Producto, ...] = ()
        self._filters = FiltrosMovimiento()
        self._results: Pagina[Movimiento] = Pagina((), 1, 1)
        self._dates: dict[str, date | None] = {"desde": None, "hasta": None}
        self.producto = ft.Dropdown(label="Producto", value="*", expanded_insets=0, expand=True,
                                    col={"xs": 12, "sm": 6})
        self.tipo = ft.Dropdown(
            label="Tipo", value="*", expanded_insets=0, expand=True, col={"xs": 12, "sm": 6},
            options=[ft.DropdownOption(key="*", text="Todos"), *opciones_movimiento()],
        )
        self.date_buttons = {
            key: ft.TextButton(label, icon=ft.Icons.CALENDAR_MONTH, on_click=self.pick_date, data=key)
            for key, label in (("desde", "Fecha inicial"), ("hasta", "Fecha final"))
        }
        self.date_error = ft.Text(color=ft.Colors.ERROR, visible=False)
        self._initial_date_error = ft.Text(color=ft.Colors.ERROR, visible=False)
        self._filter_fields = {
            "producto_id": self.producto, "tipo": self.tipo,
            "desde": self._initial_date_error, "hasta": self.date_error,
        }
        self.table = ft.DataTable(
            columns=[ft.DataColumn(ft.Text(label), numeric=index in (0, 3), on_sort=self.sort)
                     for index, label in enumerate(COLUMNS)],
            column_spacing=16,
        )
        self._table_row = table_frame(self.table)
        self._sort_hint = ft.Text("Ordenación de la página visible.", color=ft.Colors.ON_SURFACE_VARIANT, visible=False)
        self._empty = empty_text("No hay movimientos que coincidan con la consulta.", ft.Icons.HISTORY, visible=False)
        self._prev = ft.TextButton("Anterior", on_click=self.previous, disabled=True)
        self._next = ft.TextButton("Siguiente", on_click=self.next, disabled=True)
        self._page_text = ft.Text()
        self._list = ft.Column([
            ft.ResponsiveRow([self.producto, self.tipo], run_spacing=10),
            ft.Row(list(self.date_buttons.values()), wrap=True), self._initial_date_error, self.date_error,
            ft.Row([ft.Button("Aplicar filtros", icon=ft.Icons.FILTER_LIST, on_click=self.apply_filters),
                    ft.TextButton("Limpiar filtros", on_click=self.clear_filters)], wrap=True),
            ft.Row([
                ft.OutlinedButton("Exportar Excel", icon=ft.Icons.DOWNLOAD, on_click=self.export_excel),
                ft.OutlinedButton("Exportar PDF", icon=ft.Icons.DOWNLOAD, on_click=self.export_pdf),
            ], wrap=True, visible=reportes is not None),
            ft.Row([self._prev, self._page_text, self._next], wrap=True),
            self._sort_hint, self._empty, self._table_row,
        ], spacing=10, horizontal_alignment=ft.CrossAxisAlignment.STRETCH)
        self.body.controls = [self._list]

    async def load(self) -> None:
        async def operation() -> None:
            self._show_list()
            self._clear_rows()
            self._opciones = await self._productos.opciones()
            self.producto.options = [
                ft.DropdownOption(key="*", text="Todos"), *opciones_productos(self._opciones),
            ]
            valid_products = {producto.id for producto in self._opciones}
            filters = self._filters
            if filters.producto_id is not None and filters.producto_id not in valid_products:
                filters = replace(filters, producto_id=None)
            if self.producto.value not in {option.key for option in self.producto.options}:
                self.producto.value = "*"
            await self._fetch(self._results.actual if filters == self._filters else 1, filters)

        await self.run(operation, "Cargando historial…", retry=self.load, fields=self._filter_fields)

    def invalidate_history(self) -> None:
        self._show_list()
        self._clear_rows()
        self.success.show()

    def pick_date(self, event: ft.Event) -> None:
        if self.busy:
            return
        key = event.control.data

        def set_date(event: ft.Event[ft.DatePicker]) -> None:
            value = event.control.value
            if value is not None:
                self._dates[key] = value.date() if isinstance(value, datetime) else value
                self._show_dates()
                self._page.update()

        self._page.show_dialog(ft.DatePicker(
            value=self._dates[key], help_text="Fecha inicial" if key == "desde" else "Fecha final",
            cancel_text="Cancelar", confirm_text="Aceptar", on_change=set_date,
        ))

    def _show_dates(self) -> bool:
        for key, label in (("desde", "Fecha inicial"), ("hasta", "Fecha final")):
            value = self._dates[key]
            self.date_buttons[key].content = f"{label}: {value.isoformat()}" if value else label
        errors = validate_rango_fechas(self._dates["desde"], self._dates["hasta"])
        show_field_errors(self._filter_fields, errors)
        return not errors

    async def apply_filters(self, _event: ft.Event | None = None) -> None:
        if self.busy:
            return
        filters = self._selected_filters()
        if filters is None:
            self._page.update()
            return
        await self._load_page(1, filters)

    def _selected_filters(self) -> FiltrosMovimiento | None:
        fechas_validas = self._show_dates()
        producto = self.producto.value
        seleccionado = next((item.id for item in self._opciones if str(item.id) == producto), None)
        tipo = self.tipo.value
        producto_valido = seleccionado is not None or producto in ("*", None)
        tipo_valido = tipo in ("entrada", "salida", "*", None)
        self.producto.error_text = None if producto_valido else "Selecciona un producto de la lista."
        self.tipo.error_text = None if tipo_valido else "Selecciona un tipo de movimiento de la lista."
        if not (fechas_validas and producto_valido and tipo_valido):
            return None
        return FiltrosMovimiento(
            seleccionado, tipo if tipo in ("entrada", "salida") else None,
            self._dates["desde"], self._dates["hasta"],
        )

    async def export_excel(self, _event: ft.Event | None = None) -> None:
        await self._export("xlsx")

    async def export_pdf(self, _event: ft.Event | None = None) -> None:
        await self._export("pdf")

    async def _export(self, formato: FormatoReporte) -> None:
        if self.busy or self._reportes is None or self._selector_archivo is None or self._usuario_actual is None:
            return
        self.success.show()
        self.reset_status()
        filtros = self._selected_filters()
        if filtros is None:
            self._page.update()
            return
        usuario = self._usuario_actual()
        if usuario is None:
            return
        producto = next((item.nombre for item in self._opciones if item.id == filtros.producto_id), None)
        self._start("Preparando reporte…")
        try:
            archivo = await self._reportes.exportar(formato, filtros, producto)
            if usuario is not self._usuario_actual():
                self.status.show()
                return
            self.status.show("Elige dónde guardar el reporte.")
            self._page.update()
            ruta = await self._selector_archivo.save_file(
                file_name=f"inventario-{datetime.now():%Y%m%d-%H%M%S}.{formato}",
                file_type=ft.FilePickerFileType.CUSTOM, allowed_extensions=[formato], src_bytes=archivo,
            )
            if usuario is self._usuario_actual() and ruta:
                self.success.show("Reporte guardado.")
            self.status.show()
        except ApiError as error:
            reintentar = None if isinstance(error, ApiHttpError) and error.status in (401, 403, 422) else (
                lambda: self._export(formato)
            )
            self.status.show()
            await self._show_error(error, retry=reintentar, fields=self._filter_fields)
        except ReporteError as error:
            self.status.show(str(error), error=True)
        except (OSError, RuntimeError, ValueError):
            self.status.show("No se pudo guardar el reporte.", error=True)
        finally:
            self._finish()

    async def clear_filters(self, _event: ft.Event | None = None) -> None:
        if self.busy:
            return
        self.producto.value = self.tipo.value = "*"
        self._dates = dict.fromkeys(self._dates)
        self._show_dates()
        await self._load_page(1, FiltrosMovimiento())

    async def previous(self, _event: ft.Event | None = None) -> None:
        if self._results.actual > 1:
            await self._load_page(self._results.actual - 1, self._filters)

    async def next(self, _event: ft.Event | None = None) -> None:
        if self._results.actual < self._results.ultima:
            await self._load_page(self._results.actual + 1, self._filters)

    async def _load_page(self, page: int, filters: FiltrosMovimiento) -> None:
        async def fetch() -> None:
            self._clear_rows()
            await self._fetch(page, filters)

        await self.run(
            fetch, "Cargando movimientos…", retry=lambda: self._load_page(page, filters), fields=self._filter_fields,
        )

    async def _fetch(self, page: int, filters: FiltrosMovimiento) -> None:
        results = await self._movimientos.listar(filters, page=page)
        if page > results.ultima:
            results = await self._movimientos.listar(filters, page=results.ultima)
        self._results, self._filters = results, filters
        self._prev.disabled = results.actual <= 1
        self._next.disabled = results.actual >= results.ultima
        self._page_text.value = f"Página {results.actual} de {results.ultima}"
        self._empty.visible = not results.registros
        self._table_row.visible = self._sort_hint.visible = bool(results.registros)
        self._render_rows()

    def _clear_rows(self) -> None:
        self._empty.visible = self._table_row.visible = self._sort_hint.visible = False
        self._prev.disabled = self._next.disabled = True
        self._page_text.value = ""
        self.table.rows = []

    def sort(self, event: ft.DataColumnSortEvent) -> None:
        if self.busy:
            return
        self.table.sort_column_index = event.column_index
        self.table.sort_ascending = event.ascending
        self._render_rows()
        self._page.update()

    def _render_rows(self) -> None:
        registros = self._results.registros
        index = self.table.sort_column_index
        if index is not None:
            registros = sorted(
                registros, key=lambda item: _sort_key(item, index), reverse=not self.table.sort_ascending,
            )
        self.table.rows = [self._row(movimiento) for movimiento in registros]

    def _row(self, movimiento: Movimiento) -> ft.DataRow:
        async def open_detail(_event: ft.Event) -> None:
            await self.details(movimiento.id)

        values = (
            movimiento.producto_nombre, movimiento.tipo.capitalize(), str(movimiento.cantidad),
            movimiento.motivo, _fecha_texto(movimiento.created_at), movimiento.responsable,
        )
        return ft.DataRow(cells=[
            ft.DataCell(ft.TextButton(str(movimiento.id), on_click=open_detail, tooltip="Ver detalle")),
            *[ft.DataCell(ft.Text(value if len(value) <= 32 else f"{value[:31]}…", tooltip=value)) for value in values],
        ])

    async def details(self, identifier: int) -> None:
        async def fetch() -> None:
            self._show_details(await self._movimientos.consultar(identifier))

        self.success.show()
        await self.run(fetch, "Cargando detalle…", retry=lambda: self.details(identifier))

    def _show_details(self, movimiento: Movimiento) -> None:
        actions = [ft.TextButton("Volver al historial", on_click=self.back)]
        if self._gestionar:
            if movimiento.producto_id is not None:
                actions.append(ft.TextButton("Editar", on_click=lambda _: self.open_edit(movimiento)))
            actions.append(ft.TextButton("Eliminar", on_click=lambda _: self.confirm_delete(movimiento)))
        producto = f"Producto: {movimiento.producto_nombre}"
        if movimiento.producto_id is None:
            producto += " (eliminado)"
        self.body.controls = [
            ft.Text(f"Movimiento #{movimiento.id}", theme_style=ft.TextThemeStyle.TITLE_LARGE,
                    weight=ft.FontWeight.W_700),
            ft.Text(producto), ft.Text(f"Tipo: {movimiento.tipo.capitalize()}"),
            ft.Text(f"Cantidad: {movimiento.cantidad}"), ft.Text(f"Motivo: {movimiento.motivo}"),
            ft.Text(f"Fecha: {_fecha_texto(movimiento.created_at)}"),
            ft.Text(f"Responsable: {movimiento.responsable}"), ft.Row(actions, wrap=True),
        ]

    async def open_edit(self, movimiento: Movimiento) -> None:
        if not self._gestionar or movimiento.producto_id is None:
            return

        async def open_form() -> None:
            form = FormularioMovimiento(await self._productos.opciones(), movimiento=movimiento)

            def save(_event: ft.Event) -> None:
                if self.busy:
                    return
                datos = form.datos()
                self._page.update()
                if datos is not None:
                    self.confirm(
                        "Confirmar edición", f"¿Guardar los cambios del movimiento #{movimiento.id}?",
                        lambda: self._movimientos.editar(movimiento.id, datos), self._refresh, self.load,
                        "Movimiento actualizado.", fields=form.fields, invalidate=self._invalidate,
                    )

            self.body.controls = [
                ft.Text(f"Editar movimiento #{movimiento.id}", theme_style=ft.TextThemeStyle.TITLE_MEDIUM),
                *form.fields.values(),
                form_actions(ft.TextButton("Cancelar", on_click=self.back), ft.FilledButton("Guardar", on_click=save)),
            ]

        await self.run(open_form, "Cargando productos…", retry=lambda: self.open_edit(movimiento))

    async def confirm_delete(self, movimiento: Movimiento) -> None:
        if self._gestionar:
            self.confirm(
                "Confirmar eliminación", f"¿Eliminar el movimiento #{movimiento.id}?",
                lambda: self._movimientos.eliminar(movimiento.id), self._refresh, self.load,
                "Movimiento eliminado.", invalidate=self._invalidate,
            )

    def _show_list(self) -> None:
        self.body.controls = [self._list]

    async def back(self, _event: ft.Event | None = None) -> None:
        if not self.busy:
            self._show_list()
            self.reset_status()
            self._page.update()

    async def _refresh(self) -> None:
        self._show_list()
        self._clear_rows()
        await self._fetch(self._results.actual, self._filters)
