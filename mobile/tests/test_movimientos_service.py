from datetime import date, datetime, timezone
from unittest import IsolatedAsyncioTestCase, TestCase
from unittest.mock import call, create_autospec

from models import Movimiento
from services.api_client import ApiClient, ApiHttpError, ApiResponse, ApiResponseError
from services.movimientos_service import FiltrosMovimiento, MovimientosService
from services.productos_service import ProductosService
from test_productos_service import pagina_json, producto_json
from validators import MAX_STOCK, validate_movimiento, validate_rango_fechas, validate_stock


def movimiento_json(identifier=5, **changes):
    return {
        "id": identifier, "producto_id": 9, "producto_nombre": "Correa azul",
        "tipo": "entrada", "cantidad": 2, "motivo": "Reposición 🐾",
        "usuario_id": 4, "usuario": {"id": 4, "name": "Cuenta simulada"},
        "created_at": "2026-12-03T13:40:00.000000Z", "updated_at": None,
        **changes,
    }


class MovimientoContractTest(IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.api = create_autospec(ApiClient, instance=True)
        self.movimientos = MovimientosService(self.api)

    async def test_list_uses_only_contract_filters_and_preserves_metadata(self):
        filtros = FiltrosMovimiento(9, "entrada", date(2026, 12, 1), date(2026, 12, 3))
        meta = {"current_page": 2, "last_page": 3, "total": 5, "per_page": 2}
        self.api.request.return_value = ApiResponse(200, {"data": [movimiento_json()], "meta": meta})
        page = await self.movimientos.listar(filtros, page=2, per_page=2)
        self.api.request.assert_awaited_once_with("GET", "movimientos-inventario", params={
            "producto_id": 9, "tipo": "entrada", "desde": "2026-12-01", "hasta": "2026-12-03",
            "page": 2, "per_page": 2,
        })
        self.assertEqual((page.actual, page.ultima, page.total, page.meta), (2, 3, 5, meta))
        self.assertEqual(page.registros[0].created_at, datetime(2026, 12, 3, 13, 40, tzinfo=timezone.utc))

    async def test_detail_and_mutations_match_routes_statuses_and_numeric_types(self):
        datos = {"producto_id": 9, "tipo": "salida", "cantidad": 2, "motivo": "Reposición 🐾"}
        record = movimiento_json(tipo="salida")
        self.api.request.side_effect = [
            ApiResponse(200, {"data": record}), ApiResponse(201, {"data": record}),
            ApiResponse(200, {"data": record}), ApiResponse(204, None),
        ]
        self.assertEqual((await self.movimientos.consultar(5)).responsable, "Cuenta simulada")
        self.assertEqual((await self.movimientos.crear(datos)).tipo, "salida")
        self.assertEqual((await self.movimientos.editar(5, datos)).cantidad, 2)
        await self.movimientos.eliminar(5)
        self.assertEqual(self.api.request.await_args_list, [
            call("GET", "movimientos-inventario/5"), call("POST", "movimientos-inventario", json_body=datos),
            call("PATCH", "movimientos-inventario/5", json_body=datos), call("DELETE", "movimientos-inventario/5"),
        ])

    async def test_unexpected_body_fails_and_http_errors_are_preserved_without_repeating(self):
        self.api.request.return_value = ApiResponse(201, {"data": movimiento_json(cantidad=True)})
        with self.assertRaises(ApiResponseError):
            await self.movimientos.crear({})
        error = ApiHttpError(409, {"message": "El producto se eliminó y el movimiento es histórico."})
        self.api.request.side_effect = error
        with self.assertRaises(ApiHttpError) as raised:
            await self.movimientos.editar(5, {})
        self.assertIs(raised.exception, error)
        self.assertEqual(self.api.request.await_count, 2)

    async def test_stock_patch_uses_only_stock_and_reads_confirmed_product(self):
        self.api.request.return_value = ApiResponse(200, {"data": producto_json(stock=0)})
        producto = await ProductosService(self.api).actualizar_stock(9, 0)
        self.assertEqual(producto.stock, 0)
        self.api.request.assert_awaited_once_with("PATCH", "productos/9/stock", json_body={"stock": 0})

    async def test_product_options_read_all_real_contract_pages(self):
        self.api.request.side_effect = [
            ApiResponse(200, pagina_json([producto_json()], 1, 2)),
            ApiResponse(200, pagina_json([producto_json(identifier=10)], 2, 2)),
        ]
        productos = await ProductosService(self.api).opciones()
        self.assertEqual([product.id for product in productos], [9, 10])
        self.assertEqual(self.api.request.await_args_list, [
            call("GET", "productos", params={"page": 1, "per_page": 100}),
            call("GET", "productos", params={"page": 2, "per_page": 100}),
        ])


class MovimientoValidationTest(TestCase):
    def test_nullable_snapshot_dates_and_omitted_user(self):
        value = movimiento_json(producto_id=None, created_at=None)
        del value["usuario"]
        result = Movimiento.from_json(value)
        self.assertIsNone(result.producto_id)
        self.assertIsNone(result.created_at)
        self.assertEqual(result.responsable, "Usuario #4")
        for changes in ({"producto_id": False}, {"tipo": "ajuste"}, {"cantidad": 0},
                        {"created_at": "2026-12-03"}, {"usuario": {"id": 8, "name": "Cuenta"}}):
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                Movimiento.from_json(movimiento_json(**changes))

    def test_stock_exact_boundaries_and_integer_format(self):
        for value, expected in (("0", 0), ("0003", 3), (str(MAX_STOCK), MAX_STOCK)):
            self.assertEqual(validate_stock(value), (expected, {}))
        for value in (None, "", "-1", "1.0", "2e0", str(MAX_STOCK + 1), "１", "1" * 5000):
            with self.subTest(value=str(value)[:20]):
                self.assertIn("stock", validate_stock(value)[1])

    def test_movement_requires_allowed_product_type_quantity_and_motive(self):
        values = {"producto_id": "9", "tipo": "entrada", "cantidad": str(MAX_STOCK), "motivo": " Daño 🐾 "}
        data, errors = validate_movimiento(values, {9})
        self.assertEqual(data, {"producto_id": 9, "tipo": "entrada", "cantidad": MAX_STOCK, "motivo": "Daño 🐾"})
        self.assertFalse(errors)
        for field, invalid in (("producto_id", "10"), ("tipo", "ajuste"), ("cantidad", "0"), ("motivo", "á" * 256)):
            with self.subTest(field=field):
                self.assertIn(field, validate_movimiento({**values, field: invalid}, {9})[1])
        self.assertEqual(set(validate_movimiento({}, {9})[1]), set(values))
        self.assertFalse(validate_movimiento({**values, "motivo": "ñ" * 255}, {9})[1])

    def test_date_range_allows_equality_and_one_sided_filters(self):
        today, yesterday = date(2026, 12, 3), date(2026, 12, 2)
        self.assertEqual(validate_rango_fechas(today, today), {})
        self.assertEqual(validate_rango_fechas(None, yesterday), {})
        self.assertEqual(validate_rango_fechas(today, None), {})
        self.assertIn("hasta", validate_rango_fechas(today, yesterday))
