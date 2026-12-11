import asyncio
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, call, create_autospec

import flet as ft

from main import SessionNavigation
from models import Categoria, Pagina, Producto, User
from services.api_client import ApiClient, ApiConnectionError, ApiHttpError, ApiResponse, ApiResponseError, ApiTimeoutError
from services.auth_service import AuthService
from services.categorias_service import CategoriasService
from services.productos_service import FiltrosProducto, ProductosService
from test_productos_service import categoria_json, pagina_json, producto_json
from ui.screens.productos import ProductosScreen


def mock_page():
    return SimpleNamespace(
        controls=[], drawer=None, update=Mock(), show_dialog=Mock(), pop_dialog=Mock(return_value=None),
        show_drawer=AsyncMock(), close_drawer=AsyncMock(),
    )


class ProductosScreenTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.page = mock_page()
        self.productos = create_autospec(ProductosService, instance=True)
        self.categorias = create_autospec(CategoriasService, instance=True)
        self.categorias.opciones.return_value = (
            Categoria.from_json(categoria_json()),
            Categoria.from_json(categoria_json(8, "Higiene de prueba", "Gato")),
        )
        self.producto = Producto.from_json(producto_json(precio="22.10"))
        self.productos.listar.return_value = Pagina((self.producto,), 1, 1)
        self.productos.consultar.return_value = self.producto
        self.session_error = AsyncMock(return_value=False)
        self.screen = ProductosScreen(self.page, self.productos, self.categorias, True, self.session_error)

    def open_dialog(self):
        dialog = self.page.show_dialog.call_args.args[0]
        self.assertIsInstance(dialog, ft.AlertDialog)
        self.assertTrue(dialog.modal)
        return dialog

    async def fill_create(self):
        await self.screen.load()
        await self.screen.open_create()
        fields = self.screen.formulario.fields
        fields["nombre"].value = "Jabón & crema"
        fields["marca"].value = "Marca de prueba"
        fields["precio"].value = "0.01"
        fields["categoria_id"].value = "4"

    async def test_list_prints_contract_values_and_category_options(self):
        await self.screen.load()
        self.assertEqual([option.text for option in self.screen.categoria.options],
                         ["Todas", "Accesorios de prueba", "Higiene de prueba"])
        self.assertEqual([option.text for option in self.screen.tipo.options], ["Todos", "Gato", "Perro"])
        row, = self.screen._table.rows
        self.assertEqual(row.cells[0].content.content, self.producto.nombre)
        self.assertEqual([cell.content.value for cell in row.cells[1:]],
                         ["Café & Cía.", "22.10", "3", "Accesorios de prueba"])
        await row.cells[0].content.on_click(None)
        self.productos.consultar.assert_awaited_once_with(9)
        self.assertEqual(self.screen._body.controls[1].value, "ID: 9")
        self.assertEqual([button.content for button in self.screen._body.controls[-1].controls],
                         ["Volver al listado", "Editar", "Eliminar"])

    async def test_empty_catalog_does_not_offer_creation(self):
        self.categorias.opciones.return_value = ()
        self.productos.listar.return_value = Pagina((), 1, 1)
        await self.screen.load()
        self.assertTrue(self.screen._no_categories.visible)
        self.assertTrue(self.screen._empty.visible)
        self.assertTrue(self.screen._create_button.disabled)
        await self.screen.open_create()
        self.assertIsNone(self.screen.formulario)
        self.page.show_dialog.assert_not_called()

    async def test_employee_can_read_filter_and_paginate_but_cannot_manage(self):
        screen = ProductosScreen(self.page, self.productos, self.categorias, False, self.session_error)
        await screen.load()
        self.assertFalse(screen._create_button.visible)
        self.productos.listar.return_value = Pagina((self.producto,), 1, 2)
        screen.marca.value = "Café & Cía."
        await screen.apply_filters()
        self.productos.listar.return_value = Pagina((self.producto,), 2, 2)
        await screen.next()
        self.productos.listar.assert_awaited_with(FiltrosProducto(marca="Café & Cía."), page=2)
        await screen.details(9)
        self.assertEqual([button.content for button in screen._body.controls[-1].controls],
                         ["Volver al listado"])
        await screen.open_create()
        await screen.open_form(self.producto)
        await screen.confirm_delete(self.producto)
        self.assertIsNone(screen.formulario)
        self.page.show_dialog.assert_not_called()
        self.productos.eliminar.assert_not_awaited()

    async def test_filter_values_reset_page_and_are_kept_on_pagination(self):
        await self.screen.load()
        self.screen.categoria.value = "4"
        self.screen.tipo.value = ":Perro"
        self.screen.marca.value = " Café & Cía. "
        self.screen.disponible.value = "false"
        self.productos.listar.side_effect = [
            Pagina((), 1, 2), Pagina((), 2, 2), Pagina((), 1, 2),
        ]
        expected = FiltrosProducto(4, "Perro", "Café & Cía.", False)
        await self.screen.apply_filters()
        await self.screen.next()
        self.assertEqual(self.screen._page_text.value, "Página 2 de 2")
        self.assertTrue(self.screen._next.disabled)
        await self.screen.previous()
        self.assertEqual(self.productos.listar.await_args_list[-3:],
                         [call(expected, page=1), call(expected, page=2), call(expected, page=1)])

    async def test_local_form_validation_applies_rendered_fields_and_prevents_dialog(self):
        await self.screen.load()
        await self.screen.open_create()
        await self.screen.prepare_save()
        fields = self.screen.formulario.fields
        for key in ("nombre", "marca", "precio"):
            self.assertIn("error", fields[key].__dataclass_fields__)
            self.assertTrue(fields[key].error)
        self.assertIn("error_text", fields["categoria_id"].__dataclass_fields__)
        self.assertTrue(fields["categoria_id"].error_text)
        self.page.show_dialog.assert_not_called()
        self.productos.crear.assert_not_awaited()

    async def test_create_requires_confirmation_and_cancellation_never_writes(self):
        await self.fill_create()
        await self.screen.prepare_save()
        dialog = self.open_dialog()
        self.assertEqual(dialog.title.value, "Confirmar creación")
        self.productos.crear.assert_not_awaited()
        await dialog.actions[0].on_click(None)
        self.productos.crear.assert_not_awaited()
        await self.screen.prepare_save()
        await self.open_dialog().actions[1].on_click(None)
        self.productos.crear.assert_awaited_once_with({
            "nombre": "Jabón & crema", "marca": "Marca de prueba", "precio": "0.01", "categoria_id": 4,
        })
        self.assertEqual(self.productos.listar.await_count, 2)
        self.assertEqual(self.screen.resultado.value, "Producto creado.")

    async def test_edit_only_sends_stock_if_modified_and_refreshes_after_confirmation(self):
        await self.screen.load()
        await self.screen.open_form(self.producto)
        form = self.screen.formulario
        self.assertNotIn("stock", form.datos(self.categorias.opciones.return_value))
        form.fields["stock"].value = "10"
        form.fields["precio"].value = "12.08"
        await self.screen.prepare_save()
        dialog = self.open_dialog()
        self.assertEqual(dialog.title.value, "Confirmar edición")
        await dialog.actions[0].on_click(None)
        self.productos.editar.assert_not_awaited()
        await self.screen.prepare_save()
        await self.open_dialog().actions[1].on_click(None)
        self.productos.editar.assert_awaited_once_with(9, {
            "nombre": self.producto.nombre, "marca": self.producto.marca,
            "precio": "12.08", "stock": 10, "categoria_id": 4,
        })
        self.assertEqual(self.screen.resultado.value, "Producto actualizado.")
        self.assertEqual(self.productos.listar.await_count, 2)

    async def test_delete_requires_confirmation_and_recovers_last_available_page(self):
        self.productos.listar.side_effect = [
            Pagina((self.producto,), 1, 2), Pagina((self.producto,), 2, 2),
            Pagina((), 2, 1), Pagina((), 1, 1),
        ]
        await self.screen.load()
        await self.screen.next()
        await self.screen.confirm_delete(self.producto)
        dialog = self.open_dialog()
        self.assertEqual(dialog.title.value, "Confirmar eliminación")
        await dialog.actions[0].on_click(None)
        self.productos.eliminar.assert_not_awaited()
        await self.screen.confirm_delete(self.producto)
        await self.open_dialog().actions[1].on_click(None)
        self.productos.eliminar.assert_awaited_once_with(9)
        self.assertEqual(self.productos.listar.await_args_list[-2:],
                         [call(FiltrosProducto(), page=2), call(FiltrosProducto(), page=1)])
        self.assertTrue(self.screen._empty.visible)
        self.assertEqual(self.screen.resultado.value, "Producto eliminado.")

    async def test_server_422_survives_in_the_form_without_claiming_success(self):
        await self.fill_create()
        self.productos.crear.side_effect = ApiHttpError(422, {"errors": {
            "categoria_id": ["La categoría seleccionada ya no existe."], "precio": ["Precio no válido."],
        }})
        await self.screen.prepare_save()
        await self.open_dialog().actions[1].on_click(None)
        self.assertEqual(self.screen.formulario.fields["categoria_id"].error_text,
                         "La categoría seleccionada ya no existe.")
        self.assertEqual(self.screen.formulario.fields["precio"].error, "Precio no válido.")
        self.assertFalse(self.screen.resultado.visible)
        self.productos.listar.assert_awaited_once()

    async def test_duplicate_confirm_is_blocked_while_write_is_pending(self):
        await self.fill_create()
        started, release = asyncio.Event(), asyncio.Event()

        async def slow_create(_payload):
            started.set()
            await release.wait()

        self.productos.crear.side_effect = slow_create
        await self.screen.prepare_save()
        action = self.open_dialog().actions[1].on_click
        request = asyncio.create_task(action(None))
        try:
            await asyncio.wait_for(started.wait(), 2)
            self.assertTrue(self.screen.status.progress.visible)
            await self.screen.prepare_save()
            await action(None)
            self.productos.crear.assert_awaited_once()
            self.page.show_dialog.assert_called_once()
        finally:
            release.set()
            await request
        self.assertFalse(self.screen.status.progress.visible)

    async def test_read_errors_are_distinct_and_temporary_reads_can_be_retried(self):
        for error, text, retry in (
            (ApiHttpError(403, None), "permiso", False),
            (ApiHttpError(404, None), "no existe", False),
            (ApiHttpError(409, None), "conflicto", True),
            (ApiHttpError(429, None), "demasiados", True),
            (ApiHttpError(500, None), "no está disponible", True),
            (ApiHttpError(503, None), "no está disponible", True),
            (ApiTimeoutError(), "tardó", True),
            (ApiConnectionError(), "conectar", True),
            (ApiResponseError(200), "inesperada", True),
        ):
            with self.subTest(error=error):
                self.productos.consultar.side_effect = error
                await self.screen.details(9)
                self.assertIn(text, self.screen.status.text.value)
                self.assertEqual(self.screen.reintentar.visible, retry)
        self.productos.consultar.side_effect = None
        await self.screen.retry()
        self.assertEqual(self.screen._body.controls[0].value, self.producto.nombre)

    async def test_refresh_failure_after_success_retries_read_only(self):
        await self.fill_create()
        self.productos.listar.side_effect = ApiConnectionError()
        await self.screen.prepare_save()
        await self.open_dialog().actions[1].on_click(None)
        self.assertTrue(self.screen.resultado.visible)
        self.assertIn("conectar", self.screen.status.text.value)
        self.assertTrue(self.screen.reintentar.visible)
        self.productos.listar.side_effect = None
        await self.screen.retry()
        self.productos.crear.assert_awaited_once()
        self.assertEqual(self.productos.listar.await_count, 3)

    async def test_navigation_mounts_product_transport_and_401_returns_to_login(self):
        api = create_autospec(ApiClient, instance=True)
        auth = create_autospec(AuthService, instance=True)
        app = SessionNavigation(self.page, auth, api)
        app._show_dashboard(User(1, "Prueba", "demo@example.invalid", "empleado"))
        dashboard = app.dashboard
        self.page.drawer.selected_index = 1
        api.request.side_effect = [
            ApiResponse(200, pagina_json([categoria_json()])),
            ApiHttpError(401, None),
        ]
        await dashboard.select(SimpleNamespace(control=self.page.drawer))
        auth.clear_session.assert_awaited_once()
        self.assertIsNone(app.dashboard)
        self.assertIn("vencido", app.login_screen.status.text.value)
