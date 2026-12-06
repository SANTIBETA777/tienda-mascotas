from dataclasses import replace
from datetime import date, datetime
from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock, Mock, create_autospec

import flet as ft

from main import SessionNavigation
from models import Movimiento, Pagina, Producto, User
from services.api_client import (
    ApiClient, ApiConnectionError, ApiHttpError, ApiResponse, ApiResponseError, ApiTimeoutError,
)
from services.auth_service import AuthService
from services.movimientos_service import FiltrosMovimiento, MovimientosService
from services.productos_service import ProductosService
from test_movimientos_service import movimiento_json
from test_productos_service import categoria_json, pagina_json, producto_json
from ui.screens.historial import HistorialScreen
from ui.screens.inventario import InventarioScreen


class InventoryScreensTest(IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.page = Mock()
        self.productos = create_autospec(ProductosService, instance=True)
        self.movimientos = create_autospec(MovimientosService, instance=True)
        self.error = AsyncMock(return_value=False)
        self.invalidate = Mock()
        self.producto = Producto.from_json(producto_json())
        self.movimiento = Movimiento.from_json(movimiento_json())
        self.productos.opciones.return_value = (self.producto,)
        self.productos.consultar.return_value = self.producto
        self.movimientos.consultar.return_value = self.movimiento
        self.movimientos.listar.return_value = Pagina((self.movimiento,), 1, 1)
        self.inventario = InventarioScreen(self.page, self.productos, self.movimientos, self.error, self.invalidate)
        self.historial = HistorialScreen(self.page, self.productos, self.movimientos, True, self.error, self.invalidate)

    def dialog(self):
        dialog = self.page.show_dialog.call_args.args[0]
        self.assertIsInstance(dialog, ft.AlertDialog)
        return dialog

    async def open_movement(self, action, cantidad="3", motivo="Recuento físico"):
        await self.inventario.load(product_id=9)
        await action(None)
        _, qty, reason, buttons = self.inventario._form.controls
        qty.value, reason.value = cantidad, motivo
        buttons.controls[-1].on_click(None)
        return qty, reason

    async def test_stock_selected_by_actual_id_and_empty_catalog(self):
        await self.inventario.load(product_id=9)
        self.productos.consultar.assert_awaited_once_with(9)
        self.assertIn("3", self.inventario.existencias.value)
        self.assertFalse(self.inventario.agotado.visible)
        self.productos.opciones.return_value = ()
        await self.inventario.load()
        self.assertTrue(self.inventario._empty.visible)
        self.assertFalse(self.inventario.acciones.visible)

    async def test_entry_cancel_sends_nothing_then_confirm_sends_once_and_refreshes(self):
        await self.open_movement(self.inventario.entrada)
        dialog = self.dialog()
        dialog.actions[0].on_click(None)
        await dialog.actions[1].on_click(None)
        self.movimientos.crear.assert_not_awaited()
        self.inventario._form.controls[-1].controls[-1].on_click(None)
        dialog = self.dialog()
        self.productos.consultar.return_value = replace(self.producto, stock=6)
        await dialog.actions[1].on_click(None)
        await dialog.actions[1].on_click(None)
        self.movimientos.crear.assert_awaited_once_with({
            "producto_id": 9, "tipo": "entrada", "cantidad": 3, "motivo": "Recuento físico",
        })
        self.assertEqual(self.productos.consultar.await_count, 2)
        self.assertIn("6", self.inventario.existencias.value)
        self.invalidate.assert_called_once()

    async def test_exit_at_zero_shows_warning_and_uses_confirmed_stock(self):
        await self.open_movement(self.inventario.salida)
        self.productos.consultar.return_value = replace(self.producto, stock=0)
        await self.dialog().actions[1].on_click(None)
        self.assertEqual(self.movimientos.crear.await_args.args[0]["tipo"], "salida")
        self.assertTrue(self.inventario.agotado.visible)
        self.assertIn("0", self.inventario.existencias.value)

    async def test_invalid_input_and_api_insufficient_stock_are_field_errors(self):
        qty, reason = await self.open_movement(self.inventario.salida, "", "")
        self.assertTrue(qty.error and reason.error)
        self.page.show_dialog.assert_not_called()
        qty.value, reason.value = "4", "Salida"
        self.inventario._form.controls[-1].controls[-1].on_click(None)
        self.movimientos.crear.side_effect = ApiHttpError(422, {
            "errors": {"cantidad": ["La operación dejaría existencias negativas."]},
        })
        await self.dialog().actions[1].on_click(None)
        self.assertEqual(qty.error, "La operación dejaría existencias negativas.")
        self.assertIn("3", self.inventario.existencias.value)
        self.invalidate.assert_not_called()

    async def test_absolute_stock_accepts_zero_and_does_not_create_a_second_movement(self):
        await self.inventario.load(product_id=9)
        await self.inventario.editar_stock(None)
        _, stock, buttons = self.inventario._form.controls
        stock.value = "-1"
        buttons.controls[-1].on_click(None)
        self.assertTrue(stock.error)
        stock.value = "0"
        buttons.controls[-1].on_click(None)
        self.productos.consultar.return_value = replace(self.producto, stock=0)
        await self.dialog().actions[1].on_click(None)
        self.productos.actualizar_stock.assert_awaited_once_with(9, 0)
        self.movimientos.crear.assert_not_awaited()
        self.assertTrue(self.inventario.agotado.visible)

    async def test_timeout_after_write_retries_only_reads(self):
        await self.open_movement(self.inventario.entrada)
        self.movimientos.crear.side_effect = ApiTimeoutError()
        await self.dialog().actions[1].on_click(None)
        self.assertIn("No se pudo confirmar la escritura", self.inventario.status.text.value)
        self.assertTrue(self.inventario.reintentar.visible)
        await self.inventario.retry()
        self.movimientos.crear.assert_awaited_once()
        self.assertEqual(self.productos.consultar.await_count, 2)

    async def test_success_followed_by_refresh_failure_retries_only_the_query(self):
        await self.open_movement(self.inventario.entrada)
        self.productos.consultar.side_effect = ApiConnectionError()
        await self.dialog().actions[1].on_click(None)
        self.assertTrue(self.inventario.resultado.visible)
        self.assertFalse(self.inventario.existencias.visible)
        self.assertTrue(self.inventario.reintentar.visible)
        self.productos.consultar.side_effect = None
        await self.inventario.retry()
        self.movimientos.crear.assert_awaited_once()
        self.assertTrue(self.inventario.existencias.visible)

    async def test_date_picker_confirms_cancels_clears_and_blocks_inverted_range(self):
        await self.historial.load()
        desde, hasta = self.historial.date_buttons.values()
        self.historial.pick_date(SimpleNamespace(control=desde))
        picker = self.page.show_dialog.call_args.args[0]
        self.assertIsInstance(picker, ft.DatePicker)
        self.assertIsNone(self.historial._dates["desde"])
        picker.value = datetime(2026, 12, 3, 16)
        picker.on_change(SimpleNamespace(control=picker))
        self.assertEqual(desde.content, "Fecha inicial: 2026-12-03")
        self.historial.pick_date(SimpleNamespace(control=hasta))
        picker = self.page.show_dialog.call_args.args[0]
        self.assertEqual(picker.cancel_text, "Cancelar")
        self.assertIsNone(self.historial._dates["hasta"])
        picker.value = date(2026, 12, 2)
        picker.on_change(SimpleNamespace(control=picker))
        await self.historial.apply_filters()
        self.movimientos.listar.assert_awaited_once()
        self.assertTrue(self.historial.date_error.visible)
        picker.value = date(2026, 12, 3)
        picker.on_change(SimpleNamespace(control=picker))
        self.historial.producto.value, self.historial.tipo.value = "9", "entrada"
        await self.historial.apply_filters()
        self.movimientos.listar.assert_awaited_with(
            FiltrosMovimiento(9, "entrada", date(2026, 12, 3), date(2026, 12, 3)), page=1,
        )
        await self.historial.clear_filters()
        self.movimientos.listar.assert_awaited_with(FiltrosMovimiento(), page=1)
        self.assertEqual((desde.content, hasta.content), ("Fecha inicial", "Fecha final"))

    async def test_pagination_and_column_sort_preserve_filters_and_sort_only_current_page(self):
        other = replace(self.movimiento, id=8, cantidad=12)
        self.movimientos.listar.return_value = Pagina((other, self.movimiento), 1, 2)
        await self.historial.load()
        self.historial.tipo.value = "entrada"
        await self.historial.apply_filters()
        self.assertTrue(all(column.on_sort for column in self.historial.table.columns))
        self.historial.sort(SimpleNamespace(column_index=3, ascending=True))
        self.assertEqual([row.cells[0].content.content for row in self.historial.table.rows], ["5", "8"])
        self.movimientos.listar.return_value = Pagina((other,), 2, 2)
        await self.historial.next()
        self.movimientos.listar.assert_awaited_with(FiltrosMovimiento(tipo="entrada"), page=2)
        self.assertTrue(self.historial._next.disabled)
        self.assertEqual(self.historial._page_text.value, "Página 2 de 2")
        self.movimientos.listar.return_value = Pagina((), 1, 1)
        await self.historial.previous()
        self.assertTrue(self.historial._empty.visible)

    async def test_admin_can_edit_and_delete_with_confirmations_and_refresh_filters(self):
        await self.historial.load()
        self.historial.tipo.value = "entrada"
        await self.historial.apply_filters()
        await self.historial.details(5)
        self.movimientos.consultar.assert_awaited_once_with(5)
        await self.historial.open_edit(self.movimiento)
        _, _, _, quantity, _, buttons = self.historial.body.controls
        quantity.value = "4"
        buttons.controls[-1].on_click(None)
        await self.dialog().actions[1].on_click(None)
        self.movimientos.editar.assert_awaited_once_with(5, {
            "producto_id": 9, "tipo": "entrada", "cantidad": 4, "motivo": "Reposición 🐾",
        })
        self.movimientos.listar.assert_awaited_with(FiltrosMovimiento(tipo="entrada"), page=1)
        await self.historial.confirm_delete(self.movimiento)
        self.dialog().actions[0].on_click(None)
        self.movimientos.eliminar.assert_not_awaited()
        await self.historial.confirm_delete(self.movimiento)
        await self.dialog().actions[1].on_click(None)
        self.movimientos.eliminar.assert_awaited_once_with(5)
        self.assertEqual(self.invalidate.call_count, 2)

    async def test_employee_has_no_history_write_actions_and_deleted_product_has_no_edit(self):
        employee = HistorialScreen(self.page, self.productos, self.movimientos, False, self.error, self.invalidate)
        await employee.details(5)
        self.assertEqual([button.content for button in employee.body.controls[-1].controls], ["Volver al historial"])
        await employee.open_edit(self.movimiento)
        await employee.confirm_delete(self.movimiento)
        self.page.show_dialog.assert_not_called()
        historical = replace(self.movimiento, producto_id=None)
        self.movimientos.consultar.return_value = historical
        await self.historial.details(5)
        self.assertEqual(
            [button.content for button in self.historial.body.controls[-1].controls], ["Volver al historial", "Eliminar"],
        )
        self.assertIn("(eliminado)", self.historial.body.controls[1].value)

    async def test_query_errors_display_expected_messages_and_allow_retry(self):
        for error, message in (
            (ApiHttpError(403, None), "permiso"), (ApiHttpError(404, None), "ya no existe"),
            (ApiHttpError(409, {"message": "Conflicto documentado."}), "Conflicto documentado."),
            (ApiHttpError(429, None), "demasiados intentos"),
            (ApiHttpError(500, None), "no está disponible"), (ApiHttpError(503, None), "no está disponible"),
            (ApiConnectionError(), "conectar"), (ApiTimeoutError(), "tardó demasiado"),
            (ApiResponseError(200), "inesperada"),
        ):
            with self.subTest(message=message):
                self.movimientos.consultar.side_effect = error
                await self.historial.details(5)
                self.assertIn(message, self.historial.status.text.value)
                self.assertTrue(self.historial.reintentar.visible)
        self.movimientos.consultar.side_effect = None
        await self.historial.retry()
        self.assertEqual(self.historial.body.controls[0].value, "Movimiento #5")

    async def test_filter_server_422_appears_with_the_corresponding_field(self):
        await self.historial.load()
        self.movimientos.listar.side_effect = ApiHttpError(422, {"errors": {"hasta": ["Fecha no válida."]}})
        await self.historial.apply_filters()
        self.assertEqual(self.historial.date_error.value, "Fecha no válida.")


class InventoryNavigationTest(IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.page = Mock(controls=[], close_drawer=AsyncMock())
        self.auth = create_autospec(AuthService, instance=True)
        self.api = create_autospec(ApiClient, instance=True)
        self.app = SessionNavigation(self.page, self.auth, self.api)
        self.app._show_dashboard(User(1, "Cuenta simulada", "demo@example.invalid", "empleado"))
        self.dashboard = self.app.dashboard

    async def navigate(self, index):
        await self.dashboard.select(SimpleNamespace(control=SimpleNamespace(selected_index=index)))

    async def test_employee_can_write_stock_via_inventory_and_detail_and_history_reload(self):
        stock = 3
        movements = []

        async def request(method, path, **kwargs):
            nonlocal stock
            if method == "PATCH":
                self.assertEqual(path, "productos/9/stock")
                stock = kwargs["json_body"]["stock"]
                movements.append(movimiento_json(tipo="salida", cantidad=3, motivo="Ajuste de stock"))
            match path:
                case "categorias":
                    return ApiResponse(200, pagina_json([categoria_json()]))
                case "productos":
                    return ApiResponse(200, pagina_json([producto_json(stock=stock)]))
                case "productos/9" | "productos/9/stock":
                    return ApiResponse(200, {"data": producto_json(stock=stock)})
                case "movimientos-inventario":
                    return ApiResponse(200, pagina_json(movements))
            self.fail(f"Ruta inesperada: {path}")

        self.api.request.side_effect = request
        await self.navigate(1)
        products = self.dashboard._screens[1]
        await products.details(9)
        await products._body.controls[-1].controls[1].on_click(None)
        inventory = self.dashboard._screens[3]
        self.assertEqual(inventory.producto.value, "9")
        await inventory.editar_stock(None)
        inventory._form.controls[1].value = "0"
        inventory._form.controls[-1].controls[-1].on_click(None)
        await self.page.show_dialog.call_args.args[0].actions[1].on_click(None)
        await self.navigate(4)
        history = self.dashboard._screens[4]
        self.assertEqual(history.table.rows[0].cells[4].content.value, "Ajuste de stock")
        await self.navigate(1)
        self.assertEqual(products._body.controls[4].value, "Existencias: 0")
        self.assertEqual(products._table.rows[0].cells[3].content.value, "0")

    async def test_401_from_history_cleans_session(self):
        self.api.request.side_effect = ApiHttpError(401, None)
        await self.navigate(4)
        self.auth.clear_session.assert_awaited_once()
        self.assertIsNone(self.app.dashboard)
        self.assertIsNotNone(self.app.login_screen)
