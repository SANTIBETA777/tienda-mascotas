"""Consulta y gestión de productos mediante el catálogo REST."""

from collections.abc import Awaitable, Callable
from dataclasses import replace

import flet as ft

from models import Categoria, Producto
from services.api_client import ApiError, ApiHttpError
from services.categorias_service import CategoriasService
from services.productos_service import DatosProducto, FiltrosProducto, ProductosService
from ui.components import StatusMessage, SuccessMessage, session_error_message
from ui.styles import confirmation_dialog, empty_text, form_actions, form_fields, section_title, surface, table_frame
from validators import validate_producto


class FormularioProducto:
    def __init__(self, categorias: tuple[Categoria, ...], producto: Producto | None) -> None:
        self.producto = producto
        self.fields = {
            "nombre": ft.TextField(label="Nombre", value=producto.nombre if producto else "", error_max_lines=3),
            "marca": ft.TextField(label="Marca", value=producto.marca if producto else "", error_max_lines=3),
            "precio": ft.TextField(
                label="Precio", hint_text="0.00",
                value=format(producto.precio, ".2f") if producto else "", error_max_lines=3,
            ),
            "stock": ft.TextField(
                label="Existencias" if producto else "Existencias iniciales (opcional)",
                keyboard_type=ft.KeyboardType.NUMBER, value=str(producto.stock) if producto else "",
                error_max_lines=3,
            ),
            "categoria_id": ft.Dropdown(
                label="Categoría",
                expanded_insets=0,
                value=str(producto.categoria_id) if producto else None,
                options=[ft.DropdownOption(key=str(cat.id), text=cat.nombre) for cat in categorias],
            ),
        }

    def show_errors(self, errors: dict[str, str]) -> None:
        for name, field in self.fields.items():
            if isinstance(field, ft.Dropdown):
                field.error_text = errors.get(name)
            else:
                field.error = errors.get(name)

    def api_errors(self, error: ApiHttpError) -> None:
        self.show_errors({
            name: "\n".join(message for message in messages if isinstance(message, str))
            for name, messages in error.errors.items() if isinstance(messages, list)
        })

    def datos(self, categorias: tuple[Categoria, ...]) -> DatosProducto | None:
        payload, errors = validate_producto(
            {name: field.value for name, field in self.fields.items()},
            {cat.id for cat in categorias},
            editar=self.producto is not None,
        )
        self.show_errors(errors)
        if errors:
            return None
        if self.producto is not None and payload["stock"] == self.producto.stock:
            # No escribir existencias que el usuario dejó intactas.
            del payload["stock"]
        return payload


class ProductosScreen:
    def __init__(
        self,
        page: ft.Page,
        productos: ProductosService,
        categorias: CategoriasService,
        gestionar: bool,
        handle_session_error: Callable[[Exception], Awaitable[bool]],
        *,
        open_inventory: Callable[[int], Awaitable[None]] | None = None,
    ) -> None:
        self._page = page
        self._productos = productos
        self._categorias_service = categorias
        self._gestionar = gestionar
        self._handle_session_error = handle_session_error
        self._open_inventory = open_inventory
        self._detail_id: int | None = None
        self._stock_detail: int | None = None
        self._categorias: tuple[Categoria, ...] = ()
        self._filtros = FiltrosProducto()
        self._actual = self._ultima = 1
        self.busy = False
        self._dialog = None
        self._retry_action: Callable[[], Awaitable[None]] | None = None
        self.formulario: FormularioProducto | None = None
        self.status = StatusMessage()
        self.success = SuccessMessage()
        self.resultado = self.success.text
        self.reintentar = ft.TextButton("Reintentar consulta", visible=False, on_click=self.retry)

        self.categoria = ft.Dropdown(label="Categoría", value="*", expanded_insets=0, expand=True)
        self.tipo = ft.Dropdown(label="Tipo de mascota", value="*", expanded_insets=0, expand=True)
        self.marca = ft.TextField(label="Marca", expand=True)
        self.disponible = ft.Dropdown(
            label="Disponibilidad", value="*", expanded_insets=0, expand=True,
            options=[
                ft.DropdownOption(key="*", text="Todas"),
                ft.DropdownOption(key="true", text="Con existencias"),
                ft.DropdownOption(key="false", text="Sin existencias"),
            ],
        )
        self._create_button = ft.Button(
            "Crear producto", on_click=self.open_create, visible=gestionar, disabled=True
        )
        self._no_categories = ft.Text(
            "Se necesita una categoría antes de crear un producto.", visible=False, color=ft.Colors.TERTIARY,
        )
        self._empty = empty_text("No hay productos para mostrar.", ft.Icons.INVENTORY_2_OUTLINED, visible=False)
        self._table = ft.DataTable(
            columns=[ft.DataColumn(ft.Text(label), numeric=label in ("Precio", "Existencias"))
                     for label in ("Nombre", "Marca", "Precio", "Existencias", "Categoría")],
            column_spacing=20,
        )
        self._table_row = table_frame(self._table)
        self._prev = ft.TextButton("Anterior", on_click=self.previous, disabled=True)
        self._next = ft.TextButton("Siguiente", on_click=self.next, disabled=True)
        self._page_text = ft.Text()
        self._list = ft.Column([
            ft.ResponsiveRow([self.categoria, self.tipo, self.marca, self.disponible], run_spacing=10),
            ft.Row([ft.Button("Aplicar filtros", icon=ft.Icons.FILTER_LIST, on_click=self.apply_filters),
                    self._create_button], wrap=True),
            ft.Row([self._prev, self._page_text, self._next], wrap=True),
            self._no_categories, self._empty, self._table_row,
        ], spacing=12, horizontal_alignment=ft.CrossAxisAlignment.STRETCH)
        for field in (self.categoria, self.tipo, self.marca, self.disponible):
            field.col = {"xs": 12, "sm": 6, "lg": 3}
        self._create_button.icon = ft.Icons.ADD
        self._body = ft.Column([self._list], spacing=12, horizontal_alignment=ft.CrossAxisAlignment.STRETCH)
        self.control = ft.Column([
            section_title("Productos", ft.Icons.INVENTORY_2_OUTLINED, large=True),
            self.status.control, self.success.control, self.reintentar, surface(self._body),
        ], spacing=14, horizontal_alignment=ft.CrossAxisAlignment.STRETCH)

    async def load(self, *, categoria_id: int | None = None) -> None:
        async def operation() -> None:
            self._show_list()
            if categoria_id is not None:
                self._stock_detail = None
                self._filtros = FiltrosProducto(categoria_id=categoria_id)
                self._actual = 1
                self.categoria.value = str(categoria_id)
                self.tipo.value = self.disponible.value = "*"
                self.marca.value = ""
                self.marca.error = None
            self._categorias = await self._categorias_service.opciones()
            self._update_options()
            filtros = replace(
                self._filtros,
                categoria_id=self._filtros.categoria_id if any(
                    cat.id == self._filtros.categoria_id for cat in self._categorias
                ) else None,
                tipo_mascota=self._filtros.tipo_mascota if any(
                    cat.tipo_mascota == self._filtros.tipo_mascota for cat in self._categorias
                ) else None,
            )
            await self._fetch(self._actual if filtros == self._filtros else 1, filtros)
            if self._stock_detail is not None:
                self._show_details(await self._productos.consultar(self._stock_detail))
                self._stock_detail = None

        await self._run(operation, "Cargando productos…", retry=self.load)

    def invalidate_stock(self) -> None:
        if self._detail_id is not None:
            self._stock_detail = self._detail_id
        self._show_list()
        self._table.rows = []
        self._table_row.visible = self._empty.visible = False
        self._prev.disabled = self._next.disabled = True
        self._page_text.value = ""

    def _update_options(self) -> None:
        self.categoria.options = [
            ft.DropdownOption(key="*", text="Todas"),
            *[ft.DropdownOption(key=str(cat.id), text=cat.nombre) for cat in self._categorias],
        ]
        tipos = sorted({cat.tipo_mascota for cat in self._categorias})
        self.tipo.options = [
            ft.DropdownOption(key="*", text="Todos"),
            *[ft.DropdownOption(key=f":{tipo}", text=tipo) for tipo in tipos],
        ]
        for control in (self.categoria, self.tipo):
            if control.value not in {option.key for option in control.options}:
                control.value = "*"
        self._no_categories.visible = self._gestionar and not self._categorias
        self._create_button.disabled = not self._categorias

    async def apply_filters(self, _event: ft.Event | None = None) -> None:
        marca = (self.marca.value or "").strip()
        self.marca.error = "La marca admite hasta 100 caracteres." if len(marca) > 100 else None
        if self.marca.error:
            self._page.update()
            return
        filtros = FiltrosProducto(
            categoria_id=int(self.categoria.value) if self.categoria.value not in (None, "*") else None,
            tipo_mascota=self.tipo.value[1:] if self.tipo.value not in (None, "*") else None,
            marca=marca or None,
            disponible={"true": True, "false": False}.get(self.disponible.value),
        )
        await self._load_page(1, filtros)

    async def previous(self, _event: ft.Event | None = None) -> None:
        if self._actual > 1:
            await self._load_page(self._actual - 1, self._filtros)

    async def next(self, _event: ft.Event | None = None) -> None:
        if self._actual < self._ultima:
            await self._load_page(self._actual + 1, self._filtros)

    async def _load_page(self, page: int, filtros: FiltrosProducto) -> None:
        async def retry() -> None:
            await self._load_page(page, filtros)

        await self._run(lambda: self._fetch(page, filtros), "Cargando productos…", retry=retry)

    async def _fetch(self, page: int, filtros: FiltrosProducto) -> None:
        result = await self._productos.listar(filtros, page=page)
        if page > result.ultima:
            result = await self._productos.listar(filtros, page=result.ultima)
        self._actual, self._ultima, self._filtros = result.actual, result.ultima, filtros
        self._prev.disabled = self._actual <= 1
        self._next.disabled = self._actual >= self._ultima
        self._page_text.value = f"Página {self._actual} de {self._ultima}"
        self._empty.visible = not result.registros
        self._table_row.visible = bool(result.registros)
        self._table.rows = [self._row(producto) for producto in result.registros]

    def _row(self, producto: Producto) -> ft.DataRow:
        async def abrir(_event: ft.Event) -> None:
            await self.details(producto.id)

        return ft.DataRow(cells=[
            ft.DataCell(ft.TextButton(producto.nombre, on_click=abrir)),
            *[ft.DataCell(ft.Text(value)) for value in (
                producto.marca, format(producto.precio, ".2f"),
                str(producto.stock), self._category_name(producto),
            )],
        ])

    def _category_name(self, producto: Producto) -> str:
        if producto.categoria:
            return producto.categoria.nombre
        return next(
            (cat.nombre for cat in self._categorias if cat.id == producto.categoria_id),
            f"Categoría {producto.categoria_id}",
        )

    async def details(self, identifier: int) -> None:
        async def operation() -> None:
            producto = await self._productos.consultar(identifier)
            self._show_details(producto)

        await self._run(operation, "Cargando detalle…", retry=lambda: self.details(identifier))

    def _show_details(self, producto: Producto) -> None:
        self.formulario = None
        self._detail_id = producto.id
        actions = [ft.TextButton("Volver al listado", on_click=self.back)]
        if self._open_inventory is not None:
            async def open_inventory(_event: ft.Event) -> None:
                await self._open_inventory(producto.id)

            actions.append(ft.TextButton("Ver inventario", on_click=open_inventory))
        if self._gestionar:
            actions.extend([
                ft.TextButton("Editar", on_click=lambda _: self.open_form(producto), disabled=not self._categorias),
                ft.TextButton("Eliminar", on_click=lambda _: self.confirm_delete(producto)),
            ])
        self._body.controls = [
            ft.Text(producto.nombre, theme_style=ft.TextThemeStyle.TITLE_LARGE, weight=ft.FontWeight.W_700),
            ft.Text(f"ID: {producto.id}"),
            ft.Text(f"Marca: {producto.marca}"),
            ft.Text(f"Precio: {producto.precio:.2f}"),
            ft.Text(f"Existencias: {producto.stock}", color=ft.Colors.PRIMARY, weight=ft.FontWeight.W_600),
            ft.Text(f"Categoría: {self._category_name(producto)}"),
            ft.Row(actions, wrap=True),
        ]

    def _show_list(self) -> None:
        self.formulario = None
        self._detail_id = None
        self._body.controls = [self._list]

    async def back(self, _event: ft.Event | None = None) -> None:
        self._show_list()
        self.status.show()
        self.reintentar.visible = False
        self._page.update()

    async def open_create(self, _event: ft.Event | None = None) -> None:
        await self.open_form()

    async def open_form(self, producto: Producto | None = None) -> None:
        if self.busy or not self._gestionar or not self._categorias:
            return
        self.success.show()
        self.status.show()
        self.reintentar.visible = False
        self.formulario = FormularioProducto(self._categorias, producto)
        self._body.controls = [
            ft.Text("Editar producto" if producto else "Crear producto", theme_style=ft.TextThemeStyle.TITLE_LARGE),
            form_fields(list(self.formulario.fields.values())),
            form_actions(
                ft.TextButton("Cancelar", on_click=self.back),
                ft.FilledButton("Guardar", on_click=self.prepare_save),
            ),
        ]
        self._page.update()

    async def prepare_save(self, _event: ft.Event | None = None) -> None:
        form = self.formulario
        if self.busy or not self._gestionar or form is None:
            return
        datos = form.datos(self._categorias)
        self._page.update()
        if datos is None:
            return
        producto = form.producto
        if producto is None:
            self._confirm(
                "Confirmar creación", f"¿Crear «{datos['nombre']}»?",
                lambda: self._productos.crear(datos), "Producto creado.",
            )
        else:
            self._confirm(
                "Confirmar edición", f"¿Guardar cambios en «{producto.nombre}»?",
                lambda: self._productos.editar(producto.id, datos), "Producto actualizado.",
            )

    async def confirm_delete(self, producto: Producto) -> None:
        self._confirm(
            "Confirmar eliminación", f"¿Eliminar «{producto.nombre}»?",
            lambda: self._productos.eliminar(producto.id), "Producto eliminado.",
        )

    def _confirm(
        self, title: str, message: str, action: Callable[[], Awaitable[object]], success: str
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
        self._show_list()
        self.success.show(message)
        self._table.rows = []
        self._table_row.visible = self._empty.visible = False
        self._prev.disabled = self._next.disabled = True
        try:
            await self._fetch(self._actual, self._filtros)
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
        self.busy = self._body.disabled = True
        self.reintentar.visible = False
        self._retry_action = None
        self.status.show(message, busy=True)
        self._page.update()
        try:
            await operation()
        except ApiError as error:
            await self._error(error, retry)
        finally:
            if self.status.progress.visible:
                self.status.show()
            self.busy = self._body.disabled = False
            self._page.update()

    async def _error(self, error: ApiError, retry: Callable[[], Awaitable[None]] | None) -> None:
        if await self._handle_session_error(error):
            return
        if isinstance(error, ApiHttpError):
            if error.status == 422 and self.formulario is not None:
                self.formulario.api_errors(error)
            if error.status in {403, 404}:
                retry = None
        self.status.show(session_error_message(error), error=True)
        self._retry_action = retry
        self.reintentar.visible = retry is not None
