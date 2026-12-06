import unittest
from unittest.mock import call, create_autospec

from models import Categoria, Pagina, Producto
from services.api_client import ApiClient, ApiHttpError, ApiResponse, ApiResponseError
from services.categorias_service import CategoriasService
from services.productos_service import FiltrosProducto, ProductosService
from test_productos_service import categoria_json, pagina_json, producto_json


class CategoriaService84Test(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.client = create_autospec(ApiClient, instance=True)
        self.productos = create_autospec(ProductosService, instance=True)
        self.service = CategoriasService(self.client)
        self.categorias = (Categoria(4, "Accesorios", "Perro"), Categoria(8, "Higiene", "Gato"))

    async def test_paged_list_and_detail_preserve_description_and_total(self):
        raw = {**categoria_json(), "descripcion": "Descripción válida"}
        body = pagina_json([raw], 2, 2)
        body["meta"]["total"] = 16
        self.client.request.side_effect = [ApiResponse(200, body), ApiResponse(200, {"data": raw})]
        page = await self.service.listar(page=2, per_page=15)
        result = await self.service.consultar(4)
        self.assertEqual((page.actual, page.ultima, page.total), (2, 2, 16))
        self.assertEqual(page.registros, (result,))
        self.assertEqual(result.descripcion, "Descripción válida")
        self.assertEqual(self.client.request.await_args_list, [
            call("GET", "categorias", params={"page": 2, "per_page": 15}), call("GET", "categorias/4"),
        ])

    async def test_crud_uses_only_documented_routes_and_nullable_payload(self):
        data = {"nombre": "Accesorios de prueba", "descripcion": None, "tipo_mascota": "Perro"}
        raw = {"data": {"id": 4, **data}}
        self.client.request.side_effect = [ApiResponse(201, raw), ApiResponse(200, raw), ApiResponse(204, None)]
        self.assertIsNone((await self.service.crear(data)).descripcion)
        self.assertEqual((await self.service.editar(4, {"descripcion": None})).id, 4)
        await self.service.eliminar(4)
        self.assertEqual(self.client.request.await_args_list, [
            call("POST", "categorias", json_body=data),
            call("PATCH", "categorias/4", json_body={"descripcion": None}),
            call("DELETE", "categorias/4"),
        ])

    async def test_conflict_preserves_exact_message_without_other_writes(self):
        problem = ApiHttpError(409, {"message": "No se puede eliminar una categoría que contiene productos."})
        self.client.request.side_effect = problem
        with self.assertRaises(ApiHttpError) as caught:
            await self.service.eliminar(4)
        self.assertIs(caught.exception, problem)
        self.client.request.assert_awaited_once_with("DELETE", "categorias/4")

    async def test_incomplete_category_pagination_does_not_return_partial_options(self):
        body = pagina_json([categoria_json()])
        body["meta"]["total"] = 2
        self.client.request.return_value = ApiResponse(200, body)
        with self.assertRaises(ApiResponseError):
            await self.service.opciones()

    async def test_rejects_bad_category_description_and_unexpected_delete_status(self):
        self.client.request.return_value = ApiResponse(200, {"data": {**categoria_json(), "descripcion": 1}})
        with self.assertRaises(ApiResponseError):
            await self.service.consultar(4)
        with self.assertRaises(ApiResponseError):
            await self.service.eliminar(4)

    async def test_distribution_counts_all_pages_and_keeps_empty_categories(self):
        records = tuple(Producto.from_json(producto_json(identifier)) for identifier in range(1, 102))
        self.productos.listar.side_effect = [
            Pagina(records[:100], 1, 2, 101), Pagina(records[100:], 2, 2, 101),
        ]
        self.assertEqual(await self.service.distribucion(self.categorias, self.productos), {4: 101, 8: 0})
        self.assertEqual(self.productos.listar.await_args_list, [
            call(FiltrosProducto(), page=1, per_page=100),
            call(FiltrosProducto(), page=2, per_page=100),
        ])

    async def test_distribution_short_circuits_empty_categories_and_accepts_zero_products(self):
        self.assertEqual(await self.service.distribucion((), self.productos), {})
        self.productos.listar.assert_not_awaited()
        self.productos.listar.return_value = Pagina((), 1, 1, 0)
        self.assertEqual(await self.service.distribucion(self.categorias, self.productos), {4: 0, 8: 0})

    async def test_distribution_rejects_changed_totals_duplicates_and_unknown_categories(self):
        product = Producto.from_json(producto_json())
        unknown = Producto.from_json({**producto_json(), "categoria_id": 99, "categoria": None})
        for pages in (
            [Pagina((product,), 1, 2, 2), Pagina((product,), 2, 2, 2)],
            [Pagina((product,), 1, 2, 3), Pagina((product,), 2, 2, 2)],
            [Pagina((product,), 1, 1, 2)],
            [Pagina((unknown,), 1, 1, 1)],
        ):
            with self.subTest(pages=pages):
                self.productos.listar.side_effect = pages
                with self.assertRaises(ApiResponseError):
                    await self.service.distribucion(self.categorias, self.productos)

    async def test_distribution_does_not_retry_http_429_or_present_partial_totals(self):
        product = Producto.from_json(producto_json())
        self.productos.listar.side_effect = [Pagina((product,), 1, 2, 2), ApiHttpError(429, None)]
        with self.assertRaises(ApiHttpError) as caught:
            await self.service.distribucion(self.categorias, self.productos)
        self.assertEqual(caught.exception.status, 429)
        self.assertEqual(self.productos.listar.await_count, 2)
