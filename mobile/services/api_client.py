"""Transporte asíncrono para la API REST de Tienda de Mascotas."""

import asyncio
import json
import ssl
from collections.abc import Mapping
from dataclasses import dataclass, field
from http.client import HTTPException
from typing import Any, Literal, NoReturn
from urllib.error import HTTPError, URLError
from urllib.parse import unquote, urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, HTTPSHandler, Request, build_opener

from config import API_BASE_URL

type JsonObject = dict[str, Any]
type QueryValue = str | int | float | bool
type HttpMethod = Literal["GET", "POST", "PUT", "PATCH", "DELETE"]


@dataclass(frozen=True)
class ApiResponse:
    """Código HTTP y cuerpo JSON de una respuesta exitosa."""

    status: int
    body: JsonObject | None = field(repr=False)


class ApiError(Exception):
    """Error al comunicarse con la API."""


class ApiHttpError(ApiError):
    """Respuesta HTTP no exitosa con el cuerpo original, si es JSON."""

    def __init__(self, status: int, body: JsonObject | None) -> None:
        super().__init__(f"La API respondió HTTP {status}.")
        self.status = status
        self.body = body

    @property
    def message(self) -> str:
        message = self.body.get("message") if self.body is not None else None
        return message if isinstance(message, str) else str(self)

    @property
    def errors(self) -> JsonObject:
        errors = self.body.get("errors") if self.body is not None else None
        return errors if isinstance(errors, dict) else {}


class ApiResponseError(ApiError):
    """Respuesta exitosa cuyo cuerpo no es un objeto JSON válido."""

    def __init__(self, status: int) -> None:
        super().__init__(f"Respuesta JSON inválida o inesperada (HTTP {status}).")
        self.status = status


class ApiConnectionError(ApiError):
    """Fallo de red, TLS o transporte."""


class ApiTimeoutError(ApiConnectionError):
    """Se agotó el tiempo de espera del transporte."""


class _NoRedirect(HTTPRedirectHandler):
    """Impide reenviar credenciales o escrituras a otro destino."""

    def redirect_request(self, req, fp, code, msg, headers, newurl) -> None:
        return None


def _reject_json_constant(value: str) -> NoReturn:
    raise ValueError(f"Constante no válida en JSON: {value}")


def _decode_object(content: bytes, status: int) -> JsonObject:
    try:
        body = json.loads(content, parse_constant=_reject_json_constant)
    except ValueError:
        raise ApiResponseError(status) from None
    if not isinstance(body, dict):
        raise ApiResponseError(status)
    return body


class ApiClient:
    """Cliente reutilizable con Bearer en memoria y espera configurable."""

    def __init__(self, *, timeout: float = 10.0) -> None:
        self._timeout = timeout
        self._token: str | None = None
        self._opener = build_opener(
            _NoRedirect(), HTTPSHandler(context=ssl.create_default_context())
        )

    def set_token(self, token: str) -> None:
        if not token or any(not "!" <= character <= "~" for character in token):
            raise ValueError("El token debe ser texto ASCII visible sin espacios.")
        self._token = token

    def clear_token(self) -> None:
        self._token = None

    async def request(
        self,
        method: HttpMethod,
        endpoint: str,
        *,
        params: Mapping[str, QueryValue] | None = None,
        json_body: JsonObject | None = None,
        authenticated: bool = True,
    ) -> ApiResponse:
        """Envía una petición sin ocupar el bucle de eventos durante la espera."""
        url = self._build_url(endpoint, params)
        headers = {"Accept": "application/json"}
        if authenticated and self._token is not None:
            headers["Authorization"] = f"Bearer {self._token}"

        data = None
        if json_body is not None:
            data = json.dumps(json_body, ensure_ascii=False, allow_nan=False).encode("utf-8")
            headers["Content-Type"] = "application/json"

        outgoing = Request(url, data=data, headers=headers, method=method)
        return await asyncio.to_thread(self._send, outgoing)

    @staticmethod
    def _build_url(endpoint: str, params: Mapping[str, QueryValue] | None) -> str:
        parts = urlsplit(endpoint)
        path = unquote(parts.path)
        if (
            parts.scheme
            or parts.netloc
            or endpoint.startswith("//")
            or "?" in endpoint
            or "#" in endpoint
            or path.startswith("//")
            or "\\" in path
            or not path.strip("/")
            or any(segment in {".", ".."} for segment in path.split("/"))
            or any(character.isspace() or ord(character) < 32 for character in endpoint)
        ):
            raise ValueError("Usa una ruta relativa de la API y pasa la consulta en params.")

        url = f"{API_BASE_URL.rstrip('/')}/{parts.path.lstrip('/')}"
        if params:
            query = urlencode({
                name: str(value).lower() if isinstance(value, bool) else value
                for name, value in params.items()
            })
            url = f"{url}?{query}"
        return url

    def _send(self, outgoing: Request) -> ApiResponse:
        try:
            try:
                incoming = self._opener.open(outgoing, timeout=self._timeout)
            except HTTPError as error:
                incoming = error

            with incoming:
                status = incoming.getcode()
                if status == 204:
                    return ApiResponse(status, None)
                content = incoming.read()
        except TimeoutError:
            raise ApiTimeoutError("Se agotó el tiempo de espera de la API.") from None
        except URLError as error:
            if isinstance(error.reason, TimeoutError):
                raise ApiTimeoutError("Se agotó el tiempo de espera de la API.") from None
            raise ApiConnectionError("No se pudo conectar con la API.") from None
        except (OSError, HTTPException):
            raise ApiConnectionError("No se pudo completar la comunicación con la API.") from None

        if 200 <= status < 300:
            return ApiResponse(status, _decode_object(content, status))

        try:
            body = _decode_object(content, status)
        except ApiResponseError:
            body = None
        raise ApiHttpError(status, body)
