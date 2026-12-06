"""Consulta de los indicadores de resumen mediante la API."""

from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone

from models import Movimiento, ResumenInventario
from services.api_client import ApiClient, ApiResponseError
from services.movimientos_service import FiltrosMovimiento, MovimientosService


@dataclass(frozen=True)
class ActividadMensual:
    mes: date
    entradas: int
    salidas: int

    @property
    def balance(self) -> int:
        return self.entradas - self.salidas


class ResumenService:
    def __init__(self, client: ApiClient, movimientos: MovimientosService) -> None:
        self._client = client
        self._movimientos = movimientos

    async def consultar(self) -> ResumenInventario:
        response = await self._client.request("GET", "resumen")
        if response.status == 200 and response.body is not None:
            try:
                return ResumenInventario.from_json(response.body.get("data"))
            except ValueError:
                pass
        raise ApiResponseError(response.status)

    async def ultimos_movimientos(self) -> tuple[Movimiento, ...]:
        return (await self._movimientos.listar(FiltrosMovimiento(), per_page=5)).registros

    async def actividad(self, hoy: date | None = None) -> tuple[ActividadMensual, ...]:
        hoy = hoy or datetime.now(timezone.utc).date()
        mes_actual = hoy.replace(day=1)
        mes_anterior = (mes_actual - timedelta(days=1)).replace(day=1)
        primer_mes = (mes_anterior - timedelta(days=1)).replace(day=1)
        totales = {mes: {"entrada": 0, "salida": 0} for mes in (primer_mes, mes_anterior, mes_actual)}
        filtros = FiltrosMovimiento(desde=primer_mes, hasta=hoy)
        primera = await self._movimientos.listar(filtros, per_page=100)
        vistos: set[int] = set()

        for pagina in range(1, primera.ultima + 1):
            resultado = primera if pagina == 1 else await self._movimientos.listar(filtros, page=pagina, per_page=100)
            if (resultado.actual, resultado.ultima, resultado.total) != (pagina, primera.ultima, primera.total):
                raise ApiResponseError(200)
            for movimiento in resultado.registros:
                fecha = movimiento.created_at
                if fecha is None or movimiento.id in vistos:
                    raise ApiResponseError(200)
                dia = fecha.astimezone(timezone.utc).date()
                if not primer_mes <= dia <= hoy:
                    raise ApiResponseError(200)
                vistos.add(movimiento.id)
                totales[dia.replace(day=1)][movimiento.tipo] += movimiento.cantidad

        if primera.total is not None and len(vistos) != primera.total:
            raise ApiResponseError(200)
        if not vistos:
            return ()
        return tuple(ActividadMensual(mes, total["entrada"], total["salida"]) for mes, total in totales.items())
