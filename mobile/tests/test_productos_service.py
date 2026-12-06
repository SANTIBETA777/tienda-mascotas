import unittest
from decimal import Decimal
from unittest.mock import call, create_autospec

from models import Categoria
from services.api_client import ApiClient, ApiHttpError, ApiResponse, ApiResponseError
from services.categorias_service import CategoriasService
from services.productos_service import FiltrosProducto, ProductosService


def categoria_json(identifier=4, nombre="Accesorios de prueba", tipo="Perro"):
    return {
        "id": identifier, "nombre": nombre, "tipo_mascota": tipo, "descripcion": None,
        "created_at": None, "updated_at": None,
    }


def producto_json(identifier=9, *, nombre="Correa de prueba", precio="9999999999.99", stock=3):
    return {
        "id": identifier, "nombre": nombre, "marca": "Café & Cía.", "precio": precio,
        "stock": stock, "categoria_id": 4, "categoria": categoria_json(),
        "created_at": None, "updated_at": None,
    }


def pagina_json(records, page=1, last=1):
    return {"data": records, "links": {}, "meta": {"current_page": page, "last_page": last}}


class ProductosServiceTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.client = create_autospec(ApiClient, instance=True)
        self.service = ProductosService(self.client)

    async def test_pagination_and_exact_filters_preserve_false_and_decimal_string(self):
        self.client.request.return_value = ApiResponse(200, pagina_json([producto_json()], 2, 4))
        result = await self.service.listar(
            FiltrosProducto(4, "Perro", "Café & Cía.", False), page=2, per_page=10
        )
        self.client.request.assert_awaited_once_with("GET", "productos", params={
            "categoria_id": 4, "tipo_mascota": "Perro", "marca": "Café & Cía.",
            "disponible": False, "page": 2, "per_page": 10,
        })
        self.assertEqual((result.actual, result.ultima), (2, 4))
        product, = result.registros
        self.assertEqual(product.precio, Decimal("9999999999.99"))
        self.assertEqual(product.categoria, Categoria(4, "Accesorios de prueba", "Perro"))

    async def test_optional_filters_are_absent_from_an_empty_page_request(self):
        self.client.request.return_value = ApiResponse(200, pagina_json([]))
        self.assertEqual((await self.service.listar(FiltrosProducto())).registros, ())
        self.client.request.assert_awaited_once_with("GET", "productos", params={"page": 1, "per_page": 15})

    async def test_detail_reads_wrapped_resource_and_preserves_trailing_zero(self):
        raw = producto_json(precio="0.10")
        del raw["categoria"]
        self.client.request.return_value = ApiResponse(200, {"data": raw})
        product = await self.service.consultar(9)
        self.client.request.assert_awaited_once_with("GET", "productos/9")
        self.assertEqual(str(product.precio), "0.10")
        self.assertIsNone(product.categoria)

    async def test_create_update_and_delete_use_the_existing_crud_routes(self):
        raw = producto_json(precio="20.05")
        payload = {name: raw[name] for name in ("nombre", "marca", "precio", "stock", "categoria_id")}
        self.client.request.side_effect = [
            ApiResponse(201, {"data": raw}),
            ApiResponse(200, {"data": raw}),
            ApiResponse(204, None),
        ]
        self.assertEqual((await self.service.crear(payload)).id, 9)
        self.assertEqual((await self.service.editar(9, {"precio": "20.05"})).precio, Decimal("20.05"))
        self.assertIsNone(await self.service.eliminar(9))
        self.assertEqual(self.client.request.await_args_list, [
            call("POST", "productos", json_body=payload),
            call("PATCH", "productos/9", json_body={"precio": "20.05"}),
            call("DELETE", "productos/9"),
        ])

    async def test_unexpected_types_and_statuses_are_reported(self):
        for raw in (
            {**producto_json(), "precio": 10.2},
            {**producto_json(), "stock": True},
            {**producto_json(), "categoria_id": 7},
        ):
            with self.subTest(raw=raw):
                self.client.request.return_value = ApiResponse(200, {"data": raw})
                with self.assertRaises(ApiResponseError):
                    await self.service.consultar(9)
        self.client.request.return_value = ApiResponse(200, {"data": []})
        with self.assertRaises(ApiResponseError):
            await self.service.listar(FiltrosProducto())
        with self.assertRaises(ApiResponseError):
            await self.service.eliminar(9)

    async def test_error_is_propagated_without_retries(self):
        error = ApiHttpError(422, {"errors": {"stock": ["No válido."]}})
        self.client.request.side_effect = error
        with self.assertRaises(ApiHttpError) as raised:
            await self.service.crear({})
        self.assertIs(raised.exception, error)
        self.client.request.assert_awaited_once()


class CategoriasServiceTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.client = create_autospec(ApiClient, instance=True)
        self.service = CategoriasService(self.client)

    async def test_reads_all_category_pages_without_following_links(self):
        self.client.request.side_effect = [
            ApiResponse(200, pagina_json([categoria_json()], 1, 2)),
            ApiResponse(200, pagina_json([categoria_json(8, "Higiene de prueba", "Gato")], 2, 2)),
        ]
        self.assertEqual([cat.id for cat in await self.service.opciones()], [4, 8])
        self.assertEqual(self.client.request.await_args_list, [
            call("GET", "categorias", params={"page": 1, "per_page": 100}),
            call("GET", "categorias", params={"page": 2, "per_page": 100}),
        ])

    async def test_empty_categories_are_a_valid_result(self):
        self.client.request.return_value = ApiResponse(200, pagina_json([]))
        self.assertEqual(await self.service.opciones(), ())

    async def test_nonprogressing_page_is_rejected(self):
        self.client.request.side_effect = [
            ApiResponse(200, pagina_json([], 1, 2)),
            ApiResponse(200, pagina_json([], 1, 2)),
        ]
        with self.assertRaises(ApiResponseError):
            await self.service.opciones()
        self.assertEqual(self.client.request.await_count, 2)
