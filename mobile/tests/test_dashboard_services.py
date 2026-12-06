import unittest
from datetime import date
from decimal import Decimal
from unittest.mock import call, create_autospec

from services.api_client import ApiClient, ApiHttpError, ApiResponse, ApiResponseError
from services.movimientos_service import MovimientosService
from services.recursos_mascotas_service import RecursosMascotasService
from services.resumen_service import ResumenService
from test_movimientos_service import movimiento_json


def resumen_json(**cambios):
    return {"data": {
        "total_categorias": 1, "total_productos": 2, "productos_disponibles": 1,
        "productos_agotados": 1, "total_unidades": 5, "valor_total_inventario": "99999999999.01",
        "total_movimientos_entrada": 2, "total_movimientos_salida": 3, **cambios,
    }}


def recursos_json(**cambios):
    data = {
        "dog_ceo": [{"raza": "terrier", "subrazas": ["border"]}],
        "cataas": {"id": "gato-demo", "url": "https://cataas.com/cat/gato-demo", "etiquetas": ["curioso"]},
        **cambios,
    }
    return {"data": data, "errores": {clave: "Proveedor temporalmente no disponible."
                                     for clave, dato in data.items() if dato is None}}


def pagina_movimientos(items, *, pagina=1, ultima=1, total=None):
    return {"data": items, "meta": {
        "current_page": pagina, "last_page": ultima, "total": len(items) if total is None else total,
    }}


class ResumenServiceTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.client = create_autospec(ApiClient, instance=True)
        self.service = ResumenService(self.client, MovimientosService(self.client))

    async def test_solicita_resumen_y_preserva_conteos_y_valor_decimal(self):
        self.client.request.return_value = ApiResponse(200, resumen_json())
        resumen = await self.service.consultar()
        self.assertEqual(resumen.valor_total_inventario, Decimal("99999999999.01"))
        self.assertEqual((resumen.total_productos, resumen.total_unidades), (2, 5))
        self.client.request.assert_awaited_once_with("GET", "resumen")

    async def test_resumen_vacio_y_respuestas_invalidas(self):
        ceros = {field: 0 for field in resumen_json()["data"]}
        ceros["valor_total_inventario"] = "0.00"
        self.client.request.return_value = ApiResponse(200, resumen_json(**ceros))
        self.assertEqual((await self.service.consultar()).total_productos, 0)
        for data in (resumen_json(total_unidades=True), resumen_json(valor_total_inventario=2.5), {"data": {}}):
            with self.subTest(data=data), self.assertRaises(ApiResponseError):
                self.client.request.return_value = ApiResponse(200, data)
                await self.service.consultar()

    async def test_actividad_agrupa_cantidades_en_utc_cruza_ano_y_consume_todas_las_paginas(self):
        filas = [
            movimiento_json(4, tipo="salida", cantidad=8, created_at="2026-01-01T00:00:00-05:00"),
            movimiento_json(3, tipo="entrada", cantidad=5, created_at="2026-01-01T01:00:00+02:00"),
            movimiento_json(2, tipo="entrada", cantidad=7, created_at="2025-11-01T00:00:00Z"),
        ]
        self.client.request.side_effect = [
            ApiResponse(200, pagina_movimientos(filas[:2], ultima=2, total=3)),
            ApiResponse(200, pagina_movimientos(filas[2:], pagina=2, ultima=2, total=3)),
        ]
        periodos = await self.service.actividad(date(2026, 1, 8))
        self.assertEqual(
            [(item.mes, item.entradas, item.salidas, item.balance) for item in periodos],
            [(date(2025, 11, 1), 7, 0, 7), (date(2025, 12, 1), 5, 0, 5), (date(2026, 1, 1), 0, 8, -8)],
        )
        self.assertEqual(self.client.request.await_args_list, [
            call("GET", "movimientos-inventario", params={
                "desde": "2025-11-01", "hasta": "2026-01-08", "page": pagina, "per_page": 100,
            })
            for pagina in (1, 2)
        ])

    async def test_periodo_sin_registros_no_genera_datos_y_rechaza_una_pagina_duplicada(self):
        hoy = date(2026, 12, 5)
        self.client.request.return_value = ApiResponse(200, pagina_movimientos([]))
        self.assertEqual(await self.service.actividad(hoy), ())
        fila = movimiento_json(3)
        self.client.request.side_effect = [
            ApiResponse(200, pagina_movimientos([fila], ultima=2, total=2)),
            ApiResponse(200, pagina_movimientos([fila], pagina=2, ultima=2, total=2)),
        ]
        with self.assertRaises(ApiResponseError):
            await self.service.actividad(hoy)

    async def test_ultimos_movimientos_son_independientes_del_intervalo_del_grafico(self):
        self.client.request.return_value = ApiResponse(200, pagina_movimientos([
            movimiento_json(4, created_at="2024-01-01T00:00:00Z"),
            movimiento_json(3, created_at="2023-12-31T00:00:00Z"),
        ]))
        self.assertEqual([item.id for item in await self.service.ultimos_movimientos()], [4, 3])
        self.client.request.assert_awaited_once_with("GET", "movimientos-inventario", params={"page": 1, "per_page": 5})


class RecursosServiceTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.client = create_autospec(ApiClient, instance=True)
        self.service = RecursosMascotasService(self.client)

    async def test_respuesta_completa_desde_el_endpoint_propio(self):
        self.client.request.return_value = ApiResponse(200, recursos_json())
        data = await self.service.consultar()
        self.assertEqual((data.razas[0].nombre, data.razas[0].subrazas), ("terrier", ("border",)))
        self.assertEqual(data.gato.etiquetas, ("curioso",))
        self.assertEqual(data.errores, {})
        self.client.request.assert_awaited_once_with("GET", "recursos-mascotas")

    async def test_respuestas_parciales_y_lista_vacia(self):
        for faltante in ("dog_ceo", "cataas"):
            with self.subTest(proveedor=faltante):
                self.client.request.return_value = ApiResponse(200, recursos_json(**{faltante: None}))
                data = await self.service.consultar()
                self.assertEqual(set(data.errores), {faltante})
                self.assertEqual(data.razas is None, faltante == "dog_ceo")
                self.assertEqual(data.gato is None, faltante == "cataas")
        self.client.request.return_value = ApiResponse(200, recursos_json(dog_ceo=[]))
        self.assertEqual((await self.service.consultar()).razas, ())

    async def test_503_de_ambos_proveedores_avisa_por_separado(self):
        self.client.request.side_effect = ApiHttpError(503, recursos_json(dog_ceo=None, cataas=None))
        data = await self.service.consultar()
        self.assertIsNone(data.razas)
        self.assertIsNone(data.gato)
        self.assertEqual(set(data.errores), {"dog_ceo", "cataas"})

    async def test_errores_de_transporte_http_y_respuesta_inesperada(self):
        for code, body in ((401, None), (429, None), (503, {"message": "Servidor no disponible"})):
            error = ApiHttpError(code, body)
            self.client.request.side_effect = error
            with self.assertRaises(ApiHttpError) as caught:
                await self.service.consultar()
            self.assertIs(caught.exception, error)
        self.client.request.side_effect = None
        self.client.request.return_value = ApiResponse(200, {"data": {"dog_ceo": []}})
        with self.assertRaises(ApiResponseError):
            await self.service.consultar()
