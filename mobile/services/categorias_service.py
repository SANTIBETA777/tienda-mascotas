"""Categorías y distribución del catálogo mediante la API REST v1."""

from collections.abc import AsyncIterator, Awaitable, Callable

from models import Categoria, Pagina, Producto
from services.api_client import ApiClient, ApiResponse, ApiResponseError
from services.productos_service import FiltrosProducto, ProductosService

type DatosCategoria = dict[str, str | None]


async def _recorrer_paginas[T: (Categoria, Producto)](
    fetch: Callable[[int], Awaitable[Pagina[T]]],
) -> AsyncIterator[T]:
    page = 1
    ids = set()
    expected = None
    while True:
        result = await fetch(page)
        metadata = (result.ultima, result.total)
        if expected is None:
            expected = metadata
        if (
            result.actual != page or metadata != expected
            or (result.total is not None and result.ultima > 1 and not result.registros)
        ):
            raise ApiResponseError(200)
        for record in result.registros:
            if record.id in ids:
                raise ApiResponseError(200)
            ids.add(record.id)
            yield record
        if page == result.ultima:
            break
        page += 1
    if result.total is not None and result.total != len(ids):
        raise ApiResponseError(200)


class CategoriasService:
    def __init__(self, client: ApiClient) -> None:
        self._client = client

    async def listar(self, *, page: int = 1, per_page: int = 15) -> Pagina[Categoria]:
        response = await self._client.request("GET", "categorias", params={"page": page, "per_page": per_page})
        if response.status != 200:
            raise ApiResponseError(response.status)
        try:
            return Pagina.from_json(response.body, Categoria.from_json)
        except ValueError:
            raise ApiResponseError(response.status) from None

    async def consultar(self, identifier: int) -> Categoria:
        return self._categoria(await self._client.request("GET", f"categorias/{identifier}"), 200)

    async def crear(self, datos: DatosCategoria) -> Categoria:
        return self._categoria(await self._client.request("POST", "categorias", json_body=datos), 201)

    async def editar(self, identifier: int, datos: DatosCategoria) -> Categoria:
        response = await self._client.request("PATCH", f"categorias/{identifier}", json_body=datos)
        return self._categoria(response, 200)

    async def eliminar(self, identifier: int) -> None:
        response = await self._client.request("DELETE", f"categorias/{identifier}")
        if response.status != 204 or response.body is not None:
            raise ApiResponseError(response.status)

    async def opciones(self) -> tuple[Categoria, ...]:
        return tuple([categoria async for categoria in _recorrer_paginas(
            lambda page: self.listar(page=page, per_page=100)
        )])

    async def distribucion(
        self, categorias: tuple[Categoria, ...], productos: ProductosService,
    ) -> dict[int, int]:
        counts = dict.fromkeys((categoria.id for categoria in categorias), 0)
        if not counts:
            return counts
        filtros = FiltrosProducto()
        async for producto in _recorrer_paginas(
            lambda page: productos.listar(filtros, page=page, per_page=100)
        ):
            if producto.categoria_id not in counts:
                raise ApiResponseError(200)
            counts[producto.categoria_id] += 1
        return counts

    @staticmethod
    def _categoria(response: ApiResponse, expected_status: int) -> Categoria:
        if response.status == expected_status and response.body is not None:
            try:
                return Categoria.from_json(response.body.get("data"))
            except ValueError:
                pass
        raise ApiResponseError(response.status)
