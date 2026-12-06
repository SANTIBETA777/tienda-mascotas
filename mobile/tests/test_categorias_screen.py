import asyncio
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, create_autospec

from main import SessionNavigation
from models import Categoria, User
from services.api_client import ApiClient, ApiConnectionError, ApiHttpError, ApiResponse, ApiResponseError, ApiTimeoutError
from services.auth_service import AuthService
from services.categorias_service import CategoriasService
from services.productos_service import ProductosService
from test_productos_screen import mock_page
from test_productos_service import categoria_json, pagina_json
from ui.screens.categorias import CategoriasScreen


class CategoriasScreenTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.page = mock_page()
        self.service = create_autospec(CategoriasService, instance=True)
        self.productos = create_autospec(ProductosService, instance=True)
        self.session = AsyncMock(return_value=False)
        self.open_products = AsyncMock()
        self.category = Categoria(4, "Accesorios", "Perro", "Correas de evaluación")
        self.empty_category = Categoria(8, "Higiene", "Gato")
        self.service.opciones.return_value = (self.category, self.empty_category)
        self.service.consultar.return_value = self.category
        self.service.distribucion.return_value = {4: 5, 8: 0}
        self.screen = self.make_screen(True)

    def make_screen(self, admin):
        return CategoriasScreen(
            self.page, self.service, self.productos, admin, self.session, self.open_products,
        )

    def dialog(self):
        return self.page.show_dialog.call_args.args[0]

    async def fill_create(self):
        await self.screen.load()
        await self.screen.open_create()
        self.screen.fields["nombre"].value = "Aves"
        self.screen.fields["tipo_mascota"].value = "Loro"

    async def test_search_finds_categories_from_later_api_pages_without_extra_requests(self):
        data = [categoria_json(identifier, f"Categoría {identifier}") for identifier in range(1, 102)]
        data[-1]["descripcion"] = "PÉTALO DE PRUEBA"
        client = create_autospec(ApiClient, instance=True)
        client.request.side_effect = [ApiResponse(200, pagina_json(data[:100], 1, 2)),
                                      ApiResponse(200, pagina_json(data[100:], 2, 2))]
        service = CategoriasService(client)
        self.productos.listar.return_value = SimpleNamespace(actual=1, ultima=1, total=0, registros=())
        screen = CategoriasScreen(self.page, service, self.productos, False, self.session, self.open_products)
        await screen.load()
        self.assertEqual(screen.page_label.value, "Página 1 de 11")
        await screen.next()
        self.assertEqual(screen.page_label.value, "Página 2 de 11")
        screen.search.value = "pétalo"
        await screen.buscar()
        self.assertEqual(screen.page_label.value, "Página 1 de 1")
        self.assertEqual(screen.table.rows[0].cells[0].content.content, "Categoría 101")
        self.assertEqual(client.request.await_count, 2)
        self.productos.listar.assert_awaited_once()
        screen.search.value = "sin resultados"
        await screen.buscar()
        self.assertEqual(screen.empty.value, "No hay coincidencias.")

    async def test_chart_shows_counts_and_keeps_zero_categories_in_legend(self):
        await self.screen.load()
        self.assertTrue(self.screen.chart.visible)
        self.assertEqual([item.value for item in self.screen.chart.sections], [5])
        self.assertEqual([row.controls[1].value for row in self.screen.chart_legend.controls],
                         ["Accesorios: 5", "Higiene: 0"])

    async def test_empty_catalog_and_all_zero_catalog_have_distinct_states(self):
        self.service.opciones.return_value = ()
        self.service.distribucion.return_value = {}
        await self.screen.load()
        self.assertTrue(self.screen.empty.visible)
        self.assertIn("No hay categorías", self.screen.chart_status.text.value)
        self.assertFalse(self.screen.chart.visible)
        self.service.opciones.return_value = (self.category,)
        self.service.distribucion.return_value = {4: 0}
        await self.screen.load()
        self.assertFalse(self.screen.empty.visible)
        self.assertIn("No hay productos", self.screen.chart_status.text.value)
        self.assertEqual(self.screen.chart_legend.controls[0].controls[1].value, "Accesorios: 0")

    async def test_incomplete_or_offline_chart_keeps_list_and_retries_chart_only(self):
        await self.screen.load()
        for error in (ApiResponseError(200), ApiConnectionError(), ApiHttpError(429, None)):
            with self.subTest(error=error):
                self.service.distribucion.side_effect = error
                await self.screen.retry_chart()
                self.assertFalse(self.screen.chart.visible)
                self.assertEqual(self.screen.chart_legend.controls, [])
                self.assertTrue(self.screen.chart_retry.visible)
                self.assertTrue(self.screen.table_row.visible)
        self.service.distribucion.side_effect = None
        await self.screen.retry_chart()
        self.assertTrue(self.screen.chart.visible)
        self.service.opciones.assert_awaited_once()

    async def test_employee_opens_associated_products_without_management(self):
        screen = self.make_screen(False)
        await screen.load()
        self.assertFalse(screen.create_button.visible)
        await screen.details(4)
        buttons = screen.body.controls[-1].controls
        self.assertEqual([button.content for button in buttons], ["Volver al listado", "Ver productos"])
        await buttons[1].on_click(None)
        self.open_products.assert_awaited_once_with(4)
        await screen.open_create()
        await screen.open_form(self.category)
        await screen.confirm_delete(self.category)
        self.assertEqual(screen.fields, {})
        self.page.show_dialog.assert_not_called()
        self.service.eliminar.assert_not_awaited()

    async def test_validation_appears_in_real_textfield_properties_without_dialog(self):
        await self.screen.open_create()
        await self.screen.prepare_save()
        self.assertTrue(self.screen.fields["nombre"].error)
        self.assertTrue(self.screen.fields["tipo_mascota"].error)
        self.assertIsNone(self.screen.fields["descripcion"].error)
        self.page.show_dialog.assert_not_called()

    async def test_create_cancel_then_confirm_refreshes_list_and_chart(self):
        await self.fill_create()
        await self.screen.prepare_save()
        self.assertEqual(self.dialog().title.value, "Confirmar creación")
        await self.dialog().actions[0].on_click(None)
        self.service.crear.assert_not_awaited()
        self.service.opciones.return_value += (Categoria(10, "Aves", "Loro"),)
        self.service.distribucion.return_value = {4: 5, 8: 0, 10: 0}
        await self.screen.prepare_save()
        await self.dialog().actions[1].on_click(None)
        self.service.crear.assert_awaited_once_with({"nombre": "Aves", "tipo_mascota": "Loro", "descripcion": None})
        self.assertEqual(self.screen.resultado.value, "Categoría creada.")
        self.assertEqual(self.screen.chart_legend.controls[-1].controls[1].value, "Aves: 0")
        self.assertEqual(self.service.opciones.await_count, 2)

    async def test_edit_cancel_then_confirm_preserves_explicit_null_and_refreshes_legend(self):
        await self.screen.load()
        await self.screen.open_form(self.category)
        self.screen.fields["nombre"].value = "Renombrada"
        self.screen.fields["descripcion"].value = ""
        await self.screen.prepare_save(self.category)
        self.assertEqual(self.dialog().title.value, "Confirmar edición")
        await self.dialog().actions[0].on_click(None)
        self.service.editar.assert_not_awaited()
        self.service.opciones.return_value = (Categoria(4, "Renombrada", "Perro"), self.empty_category)
        await self.screen.prepare_save(self.category)
        await self.dialog().actions[1].on_click(None)
        self.service.editar.assert_awaited_once_with(4, {
            "nombre": "Renombrada", "tipo_mascota": "Perro", "descripcion": None,
        })
        self.assertEqual(self.screen.chart_legend.controls[0].controls[1].value, "Renombrada: 5")

    async def test_delete_requires_confirmation_and_updates_graph_and_list(self):
        await self.screen.load()
        await self.screen.confirm_delete(self.empty_category)
        self.assertEqual(self.dialog().title.value, "Confirmar eliminación")
        await self.dialog().actions[0].on_click(None)
        self.service.eliminar.assert_not_awaited()
        self.service.opciones.return_value = (self.category,)
        self.service.distribucion.return_value = {4: 5}
        await self.screen.confirm_delete(self.empty_category)
        await self.dialog().actions[1].on_click(None)
        self.service.eliminar.assert_awaited_once_with(8)
        self.assertEqual(len(self.screen.chart_legend.controls), 1)
        self.assertEqual(len(self.screen.table.rows), 1)

    async def test_delete_conflict_does_not_modify_associated_products_or_chart(self):
        await self.screen.load()
        message = "No se puede eliminar una categoría que contiene productos."
        self.service.eliminar.side_effect = ApiHttpError(409, {"message": message})
        await self.screen.confirm_delete(self.category)
        await self.dialog().actions[1].on_click(None)
        self.assertEqual(self.screen.status.text.value, message)
        self.assertTrue(self.screen.chart.visible)
        self.assertFalse(self.screen.resultado.visible)
        self.productos.eliminar.assert_not_awaited()
        self.service.opciones.assert_awaited_once()

    async def test_422_keeps_form_and_shows_server_errors_on_fields(self):
        await self.fill_create()
        self.service.crear.side_effect = ApiHttpError(422, {"errors": {
            "tipo_mascota": ["Tipo inválido."], "descripcion": ["Descripción inválida."],
        }})
        await self.screen.prepare_save()
        await self.dialog().actions[1].on_click(None)
        self.assertEqual(self.screen.fields["tipo_mascota"].error, "Tipo inválido.")
        self.assertEqual(self.screen.fields["descripcion"].error, "Descripción inválida.")
        self.assertFalse(self.screen.resultado.visible)

    async def test_read_errors_and_manual_retry(self):
        for error, message, retry in (
            (ApiHttpError(403, None), "permiso", False),
            (ApiHttpError(404, None), "no existe", False),
            (ApiHttpError(429, None), "demasiados", True),
            (ApiHttpError(500, None), "no está disponible", True),
            (ApiHttpError(503, None), "no está disponible", True),
            (ApiTimeoutError(), "tardó", True),
            (ApiConnectionError(), "conectar", True),
            (ApiResponseError(200), "inesperada", True),
        ):
            with self.subTest(error=error):
                self.service.consultar.side_effect = error
                await self.screen.details(4)
                self.assertIn(message, self.screen.status.text.value)
                self.assertEqual(self.screen.retry_button.visible, retry)
        self.service.consultar.side_effect = None
        await self.screen.retry()
        self.assertEqual(self.screen.body.controls[0].value, "Accesorios")

    async def test_simultaneous_confirmations_cannot_duplicate_write(self):
        await self.fill_create()
        started, release = asyncio.Event(), asyncio.Event()

        async def slow_create(_payload):
            started.set()
            await release.wait()

        self.service.crear.side_effect = slow_create
        await self.screen.prepare_save()
        confirm = self.dialog().actions[1].on_click
        pending = asyncio.create_task(confirm(None))
        try:
            await asyncio.wait_for(started.wait(), 2)
            self.assertTrue(self.screen.status.progress.visible)
            await self.screen.prepare_save()
            await confirm(None)
            self.service.crear.assert_awaited_once()
        finally:
            release.set()
            await pending
        self.assertFalse(self.screen.busy)

    async def test_catalog_refresh_failure_after_write_can_retry_only_reads(self):
        await self.fill_create()
        self.service.opciones.side_effect = ApiConnectionError()
        await self.screen.prepare_save()
        await self.dialog().actions[1].on_click(None)
        self.assertTrue(self.screen.resultado.visible)
        self.assertTrue(self.screen.retry_button.visible)
        self.assertFalse(self.screen.chart.visible)
        self.service.opciones.side_effect = None
        await self.screen.retry()
        self.service.crear.assert_awaited_once()
        self.assertTrue(self.screen.chart.visible)


class CatalogIntegration84Test(unittest.IsolatedAsyncioTestCase):
    async def test_categories_401_uses_the_existing_session_cleanup(self):
        page = mock_page()
        api = create_autospec(ApiClient, instance=True)
        auth = create_autospec(AuthService, instance=True)
        app = SessionNavigation(page, auth, api)
        app._show_dashboard(User(1, "Prueba", "demo@example.invalid", "empleado"))
        api.request.side_effect = [
            ApiResponse(200, pagina_json([categoria_json()])), ApiHttpError(401, None),
        ]
        page.drawer.selected_index = 2
        await app.dashboard.select(SimpleNamespace(control=page.drawer))
        auth.clear_session.assert_awaited_once()
        self.assertIsNone(app.dashboard)
        self.assertIn("vencido", app.login_screen.status.text.value)

    async def test_category_changes_reach_product_dropdown_and_clear_invalid_filter(self):
        page = mock_page()
        api = create_autospec(ApiClient, instance=True)
        auth = create_autospec(AuthService, instance=True)
        records = {4: categoria_json()}

        async def request(method, path, *, params=None, json_body=None):
            if method == "GET" and path == "categorias":
                return ApiResponse(200, pagina_json(list(records.values())))
            if method == "GET" and path == "productos":
                return ApiResponse(200, pagina_json([]))
            if method == "GET" and path == "categorias/12":
                return ApiResponse(200, {"data": records[12]})
            if method == "POST" and path == "categorias":
                records[12] = {"id": 12, **json_body}
                return ApiResponse(201, {"data": records[12]})
            if method == "PATCH" and path == "categorias/12":
                records[12] = {"id": 12, **json_body}
                return ApiResponse(200, {"data": records[12]})
            if method == "DELETE" and path == "categorias/12":
                del records[12]
                return ApiResponse(204, None)
            raise AssertionError((method, path))

        api.request.side_effect = request
        app = SessionNavigation(page, auth, api)
        app._show_dashboard(User(1, "Prueba", "demo@example.invalid", "administrador"))
        dashboard, drawer = app.dashboard, page.drawer
        cat, products = dashboard._categorias, dashboard._productos

        async def select(index):
            drawer.selected_index = index
            await dashboard.select(SimpleNamespace(control=drawer))

        await select(2)
        await cat.open_create()
        cat.fields["nombre"].value = "Nueva"
        cat.fields["tipo_mascota"].value = "Ave"
        await cat.prepare_save()
        await page.show_dialog.call_args.args[0].actions[1].on_click(None)
        await select(1)
        self.assertIn("Nueva", [item.text for item in products.categoria.options])

        await select(2)
        await cat.details(12)
        await cat.body.controls[-1].controls[2].on_click(None)
        cat.fields["nombre"].value = "Renombrada"
        await cat.body.controls[-1].controls[1].on_click(None)
        await page.show_dialog.call_args.args[0].actions[1].on_click(None)
        await cat.details(12)
        await cat.body.controls[-1].controls[1].on_click(None)
        self.assertEqual(dashboard.drawer.selected_index, 1)
        self.assertEqual(products.categoria.value, "12")
        self.assertIn("Renombrada", [item.text for item in products.categoria.options])
        api.request.assert_awaited_with("GET", "productos", params={"categoria_id": 12, "page": 1, "per_page": 15})

        await select(2)
        await cat.details(12)
        await cat.body.controls[-1].controls[3].on_click(None)
        await page.show_dialog.call_args.args[0].actions[1].on_click(None)
        await select(1)
        self.assertNotIn("12", [item.key for item in products.categoria.options])
        self.assertEqual(products.categoria.value, "*")
        api.request.assert_awaited_with("GET", "productos", params={"page": 1, "per_page": 15})
