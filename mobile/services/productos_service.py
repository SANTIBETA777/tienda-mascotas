"""Operaciones de productos del contrato REST v1."""

from dataclasses import dataclass

from models import Pagina, Producto
from services.api_client import ApiClient, ApiResponse, ApiResponseError, QueryValue

type DatosProducto = dict[str, str | int]


@dataclass(frozen=True)
class FiltrosProducto:
    categoria_id: int | None = None
    tipo_mascota: str | None = None
    marca: str | None = None
    disponible: bool | None = None

    def params(self) -> dict[str, QueryValue]:
        values = {
            "categoria_id": self.categoria_id,
            "tipo_mascota": self.tipo_mascota,
            "marca": self.marca,
            "disponible": self.disponible,
        }
        return {name: value for name, value in values.items() if value is not None}


class ProductosService:
    def __init__(self, client: ApiClient) -> None:
        self._client = client

    async def listar(
        self, filtros: FiltrosProducto, *, page: int = 1, per_page: int = 15
    ) -> Pagina[Producto]:
        params = {**filtros.params(), "page": page, "per_page": per_page}
        response = await self._client.request("GET", "productos", params=params)
        if response.status != 200:
            raise ApiResponseError(response.status)
        try:
            return Pagina.from_json(response.body, Producto.from_json)
        except ValueError:
            raise ApiResponseError(response.status) from None

    async def consultar(self, identifier: int) -> Producto:
        return self._producto(await self._client.request("GET", f"productos/{identifier}"), 200)

    async def opciones(self) -> tuple[Producto, ...]:
        productos = []
        page = 1
        while True:
            result = await self.listar(FiltrosProducto(), page=page, per_page=100)
            productos.extend(result.registros)
            if page >= result.ultima:
                return tuple(productos)
            page += 1

    async def actualizar_stock(self, identifier: int, stock: int) -> Producto:
        response = await self._client.request(
            "PATCH", f"productos/{identifier}/stock", json_body={"stock": stock},
        )
        return self._producto(response, 200)

    async def crear(self, datos: DatosProducto) -> Producto:
        return self._producto(await self._client.request("POST", "productos", json_body=datos), 201)

    async def editar(self, identifier: int, datos: DatosProducto) -> Producto:
        response = await self._client.request("PATCH", f"productos/{identifier}", json_body=datos)
        return self._producto(response, 200)

    async def eliminar(self, identifier: int) -> None:
        response = await self._client.request("DELETE", f"productos/{identifier}")
        if response.status != 204 or response.body is not None:
            raise ApiResponseError(response.status)

    @staticmethod
    def _producto(response: ApiResponse, expected_status: int) -> Producto:
        if response.status == expected_status and response.body is not None:
            try:
                return Producto.from_json(response.body.get("data"))
            except ValueError:
                pass
        raise ApiResponseError(response.status)
