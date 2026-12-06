import asyncio
import unittest
from datetime import date, datetime, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, create_autospec

import flet as ft
import flet_charts as charts

from main import SessionNavigation
from models import Movimiento, RecursosMascotas, ResumenInventario, User
from services.api_client import ApiClient, ApiConnectionError, ApiHttpError, ApiResponse
from services.auth_service import AuthService
from services.recursos_mascotas_service import RecursosMascotasService
from services.resumen_service import ActividadMensual, ResumenService
from test_dashboard_services import pagina_movimientos, recursos_json, resumen_json
from test_movimientos_service import movimiento_json
from test_productos_service import pagina_json, producto_json
from ui.screens.resumen import ResumenScreen


def descendientes(control):
    yield control
    content = getattr(control, "content", None)
    if isinstance(content, ft.Control):
        yield from descendientes(content)
    for child in getattr(control, "controls", ()):
        yield from descendientes(child)


def textos(control):
    return [
        item.value if isinstance(item, ft.Text) else item.label
        for item in descendientes(control) if isinstance(item, (ft.Text, ft.Semantics))
    ]


class ResumenScreenTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.page = Mock()
        self.resumen = create_autospec(ResumenService, instance=True)
        self.recursos = create_autospec(RecursosMascotasService, instance=True)
        self.handler = AsyncMock(return_value=True)
        self.resumen.consultar.return_value = ResumenInventario.from_json(resumen_json()["data"])
        self.resumen.actividad.return_value = (
            ActividadMensual(date(2026, 10, 1), 3, 0),
            ActividadMensual(date(2026, 11, 1), 0, 0),
            ActividadMensual(date(2026, 12, 1), 1, 8),
        )
        self.resumen.ultimos_movimientos.return_value = (Movimiento.from_json(movimiento_json()),)
        self.recursos.consultar.return_value = RecursosMascotas.from_json(recursos_json())
        self.screen = ResumenScreen(self.page, self.resumen, self.recursos, self.handler)

    async def test_dashboard_renderiza_indicadores_graficos_ultimos_y_recursos(self):
        await self.screen.load()
        valores = textos(self.screen.control)
        self.assertIn("Valor del inventario: 99999999999.01", valores)
        self.assertIn("Productos agotados: 1", valores)
        self.assertIn("#5 · Correa azul · Entrada de 2 · 2026-12-03", valores)
        self.assertIn("terrier · border", valores)
        self.assertIn("Etiquetas: curioso", valores)
        actividad = list(descendientes(self.screen._actividad.result))
        barras = next(item for item in actividad if isinstance(item, charts.BarChart))
        linea = next(item for item in actividad if isinstance(item, charts.LineChart))
        self.assertEqual([[rod.to_y for rod in group.rods] for group in barras.groups], [[3, 0], [0, 0], [1, 8]])
        self.assertEqual([point.y for point in linea.data_series[0].points], [3, 0, -7])

    async def test_vacios_eliminan_graficos_y_mantienen_estados_distintos(self):
        self.resumen.actividad.return_value = ()
        self.resumen.ultimos_movimientos.return_value = ()
        recursos = recursos_json(dog_ceo=[])
        recursos["data"]["cataas"]["etiquetas"] = []
        self.recursos.consultar.return_value = RecursosMascotas.from_json(recursos)
        await self.screen.load()
        valores = textos(self.screen.control)
        for label in ("No hay movimientos en los tres meses consultados.", "Todavía no hay movimientos de inventario.",
                      "No se recibieron razas.", "Sin etiquetas."):
            self.assertIn(label, valores)
        self.assertFalse(any(isinstance(item, (charts.BarChart, charts.LineChart))
                             for item in descendientes(self.screen._actividad.result)))
        self.assertFalse(self.screen._recursos.retry.visible)

    async def test_fallo_independiente_y_recursos_parciales_permiten_reintentar_solo_su_consulta(self):
        self.resumen.actividad.side_effect = ApiConnectionError()
        self.recursos.consultar.return_value = RecursosMascotas.from_json(recursos_json(dog_ceo=None))
        await self.screen.load()
        self.assertTrue(self.screen._actividad.retry.visible)
        self.assertTrue(self.screen._recursos.retry.visible)
        self.assertIn("Productos: 2", textos(self.screen.control))
        self.assertIn("Etiquetas: curioso", textos(self.screen.control))
        self.assertIn("Proveedor temporalmente no disponible.", textos(self.screen.control))
        self.resumen.actividad.side_effect = None
        await self.screen._actividad.retry.on_click(None)
        self.recursos.consultar.return_value = RecursosMascotas.from_json(recursos_json())
        await self.screen._recursos.retry.on_click(None)
        self.assertFalse(self.screen._recursos.retry.visible)
        self.assertEqual(self.resumen.actividad.await_count, 2)
        self.assertEqual(self.recursos.consultar.await_count, 2)
        self.resumen.consultar.assert_awaited_once()
        self.resumen.ultimos_movimientos.assert_awaited_once()

    async def test_401_concurrentes_invalidan_la_sesion_una_vez(self):
        self.resumen.consultar.side_effect = ApiHttpError(401, None)
        self.resumen.actividad.side_effect = ApiHttpError(401, None)
        self.recursos.consultar.side_effect = ApiHttpError(401, None)
        await self.screen.load()
        self.handler.assert_awaited_once()
        self.assertFalse(self.screen.busy)

    async def test_los_datos_previos_no_aparecen_mientras_se_actualiza(self):
        await self.screen.load()
        espera = asyncio.Event()

        async def consulta():
            await espera.wait()
            return ResumenInventario.from_json(resumen_json(total_unidades=7)["data"])

        self.resumen.consultar.side_effect = consulta
        self.screen.prepare()
        self.assertNotIn("Unidades en existencias: 5", textos(self.screen.control))
        loading = asyncio.create_task(self.screen.load())
        await asyncio.sleep(0)
        espera.set()
        await loading
        self.assertIn("Unidades en existencias: 7", textos(self.screen.control))
        self.recursos.consultar.assert_awaited_once()


class DashboardNavigationTest(unittest.IsolatedAsyncioTestCase):
    async def test_dashboard_actualiza_los_tres_paneles_tras_ajuste_de_inventario_y_admite_temas(self):
        page = Mock(controls=[], close_drawer=AsyncMock(), theme_mode=ft.ThemeMode.LIGHT)
        api = create_autospec(ApiClient, instance=True)
        auth = create_autospec(AuthService, instance=True)
        user = User(1, "Cuenta simulada", "demo@example.invalid", "empleado")
        auth.login.return_value = user
        stock = 3
        movimientos = []
        momento = datetime.now(timezone.utc).isoformat()

        async def request(method, path, **kwargs):
            nonlocal stock
            if method == "PATCH":
                self.assertEqual((path, kwargs["json_body"]), ("productos/9/stock", {"stock": 0}))
                stock = 0
                movimientos.append(movimiento_json(tipo="salida", cantidad=3, created_at=momento))
            match path:
                case "resumen":
                    return ApiResponse(200, resumen_json(total_unidades=stock, total_movimientos_salida=len(movimientos)))
                case "recursos-mascotas":
                    return ApiResponse(200, recursos_json())
                case "productos":
                    return ApiResponse(200, pagina_json([producto_json(stock=stock)]))
                case "productos/9" | "productos/9/stock":
                    return ApiResponse(200, {"data": producto_json(stock=stock)})
                case "movimientos-inventario":
                    return ApiResponse(200, pagina_movimientos(movimientos))
            self.fail(f"Ruta inesperada: {path}")

        api.request.side_effect = request
        app = SessionNavigation(page, auth, api)
        await app.login("demo@example.invalid", "prueba")
        dashboard = app.dashboard
        self.assertIn("Unidades en existencias: 3", textos(dashboard.content))
        dashboard.theme_button.on_click(None)
        self.assertEqual(page.theme_mode, ft.ThemeMode.DARK)
        self.assertEqual(dashboard.theme_button.tooltip, "Activar tema claro")
        dashboard.theme_button.on_click(None)
        self.assertEqual(page.theme_mode, ft.ThemeMode.LIGHT)

        await dashboard.open_product_inventory(9)
        inventario = dashboard._screens[3]
        await inventario.editar_stock(None)
        inventario._form.controls[1].value = "0"
        inventario._form.controls[-1].controls[-1].on_click(None)
        await page.show_dialog.call_args.args[0].actions[1].on_click(None)
        self.assertTrue(inventario.agotado.visible)
        self.assertTrue(inventario.success.control.visible)
        await dashboard.select(SimpleNamespace(control=SimpleNamespace(selected_index=0)))
        valores = textos(dashboard.content)
        self.assertIn("Unidades en existencias: 0", valores)
        self.assertIn("Movimientos de salida: 1", valores)
        self.assertTrue(any("Salida de 3" in valor for valor in valores if valor))
        barras = next(c for c in descendientes(dashboard._screens[0]._actividad.result) if isinstance(c, charts.BarChart))
        self.assertEqual(barras.groups[-1].rods[1].to_y, 3)
        self.assertEqual([entry.args[1] for entry in api.request.await_args_list].count("recursos-mascotas"), 1)
