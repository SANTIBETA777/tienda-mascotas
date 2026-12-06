"""Operaciones de movimientos de inventario del contrato REST v1."""

from dataclasses import dataclass
from datetime import date

from models import Movimiento, Pagina, TipoMovimiento
from services.api_client import ApiClient, ApiResponse, ApiResponseError, QueryValue

type DatosMovimiento = dict[str, str | int]

MOVIMIENTOS = "movimientos-inventario"


@dataclass(frozen=True)
class FiltrosMovimiento:
    producto_id: int | None = None
    tipo: TipoMovimiento | None = None
    desde: date | None = None
    hasta: date | None = None

    def params(self) -> dict[str, QueryValue]:
        values = {
            "producto_id": self.producto_id,
            "tipo": self.tipo,
            "desde": self.desde.isoformat() if self.desde else None,
            "hasta": self.hasta.isoformat() if self.hasta else None,
        }
        return {name: value for name, value in values.items() if value is not None}


class MovimientosService:
    def __init__(self, client: ApiClient) -> None:
        self._client = client

    async def listar(
        self, filtros: FiltrosMovimiento, *, page: int = 1, per_page: int = 15
    ) -> Pagina[Movimiento]:
        response = await self._client.request(
            "GET", MOVIMIENTOS, params={**filtros.params(), "page": page, "per_page": per_page},
        )
        if response.status == 200:
            try:
                return Pagina.from_json(response.body, Movimiento.from_json)
            except ValueError:
                pass
        raise ApiResponseError(response.status)

    async def consultar(self, identifier: int) -> Movimiento:
        return self._movimiento(await self._client.request("GET", f"{MOVIMIENTOS}/{identifier}"), 200)

    async def crear(self, datos: DatosMovimiento) -> Movimiento:
        return self._movimiento(await self._client.request("POST", MOVIMIENTOS, json_body=datos), 201)

    async def editar(self, identifier: int, datos: DatosMovimiento) -> Movimiento:
        response = await self._client.request("PATCH", f"{MOVIMIENTOS}/{identifier}", json_body=datos)
        return self._movimiento(response, 200)

    async def eliminar(self, identifier: int) -> None:
        response = await self._client.request("DELETE", f"{MOVIMIENTOS}/{identifier}")
        if response.status != 204 or response.body is not None:
            raise ApiResponseError(response.status)

    @staticmethod
    def _movimiento(response: ApiResponse, expected_status: int) -> Movimiento:
        if response.status == expected_status and response.body is not None:
            try:
                return Movimiento.from_json(response.body.get("data"))
            except ValueError:
                pass
        raise ApiResponseError(response.status)
