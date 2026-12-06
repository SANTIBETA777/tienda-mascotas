"""Consulta de los recursos externos de mascotas a través de la API propia."""

from models import RecursosMascotas
from services.api_client import ApiClient, ApiHttpError, ApiResponseError


class RecursosMascotasService:
    def __init__(self, client: ApiClient) -> None:
        self._client = client

    async def consultar(self) -> RecursosMascotas:
        try:
            response = await self._client.request("GET", "recursos-mascotas")
        except ApiHttpError as error:
            if error.status != 503:
                raise
            try:
                recursos = RecursosMascotas.from_json(error.body)
            except ValueError:
                raise error from None
            if recursos.razas is not None or recursos.gato is not None:
                raise
            return recursos

        if response.status == 200:
            try:
                recursos = RecursosMascotas.from_json(response.body)
            except ValueError:
                pass
            else:
                if recursos.razas is not None or recursos.gato is not None:
                    return recursos
        raise ApiResponseError(response.status)
