"""Consulta y operaciones de existencias confirmadas por la API."""

from collections.abc import Awaitable, Callable

import flet as ft

from models import Producto
from services.movimientos_service import MovimientosService
from services.productos_service import ProductosService
from ui.components import FormularioMovimiento, InventoryPanel, notice, opciones_productos, show_field_errors
from ui.styles import empty_text, form_actions
from validators import validate_stock


class InventarioScreen(InventoryPanel):
    def __init__(
        self, page: ft.Page, productos: ProductosService, movimientos: MovimientosService,
        handle_session_error: Callable[[Exception], Awaitable[bool]], invalidate: Callable[[], None],
    ) -> None:
        super().__init__(page, "Inventario", handle_session_error, icon=ft.Icons.WAREHOUSE_OUTLINED)
        self._productos = productos
        self._movimientos = movimientos
        self._invalidate = invalidate
        self._opciones: tuple[Producto, ...] = ()
        self._producto: Producto | None = None
        self.producto = ft.Dropdown(label="Producto", expanded_insets=0, expand=True, on_select=self.select)
        self.existencias = ft.Text(
            visible=False, color=ft.Colors.PRIMARY, theme_style=ft.TextThemeStyle.TITLE_LARGE,
            weight=ft.FontWeight.W_600,
        )
        self.agotado = notice("Agotado", ft.Icons.WARNING_AMBER_ROUNDED, ft.Colors.TERTIARY)
        self.agotado.visible = False
        self.acciones = ft.Row([
            ft.Button("Registrar entrada", icon=ft.Icons.ARROW_DOWNWARD, on_click=self.entrada),
            ft.Button("Registrar salida", icon=ft.Icons.ARROW_UPWARD, on_click=self.salida),
            ft.Button("Actualizar existencias", icon=ft.Icons.TUNE, on_click=self.editar_stock),
        ], wrap=True, visible=False)
        self._empty = empty_text("No hay productos para consultar.", ft.Icons.INVENTORY_2_OUTLINED, visible=False)
        self._form = ft.Column(spacing=12, horizontal_alignment=ft.CrossAxisAlignment.STRETCH)
        self.body.controls = [
            ft.Row([self.producto]), self._empty, self.existencias, self.agotado, self.acciones, self._form,
        ]

    async def load(self, *, product_id: int | None = None) -> None:
        if product_id is not None and not self.busy:
            self.producto.value = str(product_id)
            self.success.show()
        await self.run(self._load, "Cargando inventario…", retry=self.load)

    async def _load(self) -> None:
        self._clear_form()
        self._show_stock(None)
        self._opciones = await self._productos.opciones()
        self.producto.options = opciones_productos(self._opciones)
        self._empty.visible = not self._opciones
        if self.producto.value not in {option.key for option in self.producto.options}:
            self.producto.value = None
        await self._fetch_stock()

    def invalidate_stock(self) -> None:
        self._clear_form()
        self._show_stock(None)
        self.success.show()

    async def select(self, _event: ft.Event | None = None) -> None:
        if self.busy:
            return
        self.success.show()
        self._clear_form()
        await self.run(self._fetch_stock, "Consultando existencias…", retry=self.select)

    async def _fetch_stock(self) -> None:
        self._show_stock(None)
        if self.producto.value:
            self._show_stock(await self._productos.consultar(int(self.producto.value)))

    def _show_stock(self, producto: Producto | None) -> None:
        self._producto = producto
        self.existencias.visible = self.acciones.visible = producto is not None
        self.existencias.value = f"Existencias confirmadas: {producto.stock}" if producto is not None else ""
        self.agotado.visible = producto is not None and producto.stock == 0

    async def entrada(self, _event: ft.Event) -> None:
        self._movement_form("entrada")

    async def salida(self, _event: ft.Event) -> None:
        self._movement_form("salida")

    def _movement_form(self, tipo: str) -> None:
        producto = self._producto
        if self.busy or producto is None:
            return
        form = FormularioMovimiento(self._opciones, producto_id=producto.id, tipo=tipo)
        fields = {
            "producto_id": self.producto,
            "cantidad": form.fields["cantidad"],
            "motivo": form.fields["motivo"],
        }

        def save(_event: ft.Event) -> None:
            if self.busy:
                return
            datos = form.datos()
            self._page.update()
            if datos is not None:
                self.confirm(
                    f"Confirmar {tipo}", f"¿Registrar {tipo} de {datos['cantidad']} unidades para «{producto.nombre}»?",
                    lambda: self._movimientos.crear(datos), self._refresh, self.load,
                    f"{tipo.capitalize()} registrada.", fields=fields, invalidate=self._invalidate,
                )

        self._open_form(f"Registrar {tipo}", [fields["cantidad"], fields["motivo"]], save)

    async def editar_stock(self, _event: ft.Event) -> None:
        producto = self._producto
        if self.busy or producto is None:
            return
        stock = ft.TextField(
            label="Nuevas existencias", value=str(producto.stock),
            keyboard_type=ft.KeyboardType.NUMBER, error_max_lines=3,
        )
        fields = {"stock": stock}

        def save(_event: ft.Event) -> None:
            if self.busy:
                return
            value, errors = validate_stock(stock.value)
            show_field_errors(fields, errors)
            self._page.update()
            if value is not None:
                self.confirm(
                    "Confirmar ajuste de existencias", f"¿Fijar las existencias de «{producto.nombre}» en {value}?",
                    lambda: self._productos.actualizar_stock(producto.id, value), self._refresh, self.load,
                    "Ajuste de existencias confirmado.", fields=fields, invalidate=self._invalidate,
                )

        self._open_form("Actualizar existencias", [stock], save)

    def _open_form(
        self, title: str, fields: list[ft.Control], save: Callable[[ft.Event], None],
    ) -> None:
        self.reset_status()
        self.success.show()
        self.producto.disabled = True
        self.acciones.disabled = True
        self._form.controls = [
            ft.Text(title, theme_style=ft.TextThemeStyle.TITLE_MEDIUM), *fields,
            form_actions(ft.TextButton("Cancelar", on_click=self.cancel), ft.FilledButton("Guardar", on_click=save)),
        ]
        self._page.update()

    def cancel(self, _event: ft.Event) -> None:
        if not self.busy:
            self._clear_form()
            self.reset_status()
            self._page.update()

    def _clear_form(self) -> None:
        self._form.controls = []
        self.producto.error_text = None
        self.producto.disabled = self.acciones.disabled = False

    async def _refresh(self) -> None:
        self._clear_form()
        await self._fetch_stock()
