"""Operaciones de sesión con Sanctum y almacenamiento nativo seguro."""

import asyncio
import sqlite3

from flet_secure_storage import SecureStorage

from models import User
from services.api_client import ApiClient, ApiConnectionError, ApiHttpError, ApiResponseError
from services.offline import OfflineApiClient

SESSION_KEY = "tienda_mascotas.api_v1.session"
DEVICE_NAME = "Tienda de Mascotas Flet"


class SessionStorageError(Exception):
    """No se pudo completar una operación de almacenamiento seguro."""


def _read_user(body: object, status: int) -> User:
    if isinstance(body, dict):
        user_id = body.get("id")
        name = body.get("name")
        email = body.get("email")
        role = body.get("role")
        if (
            type(user_id) is int
            and isinstance(name, str)
            and isinstance(email, str)
            and role in ("administrador", "empleado")
        ):
            return User(user_id, name, email, role)
    raise ApiResponseError(status)


class AuthService:
    def __init__(self, client: ApiClient, storage: SecureStorage) -> None:
        self._client = client
        self._storage = storage

    async def login(self, email: str, password: str) -> User:
        response = await self._client.request(
            "POST",
            "login",
            json_body={"email": email, "password": password, "device_name": DEVICE_NAME},
            authenticated=False,
        )
        body = response.body
        if response.status != 200 or body is None or body.get("token_type") != "Bearer":
            raise ApiResponseError(response.status)
        user = _read_user(body.get("user"), response.status)
        token = body.get("access_token")
        if not isinstance(token, str):
            raise ApiResponseError(response.status)
        try:
            self._client.set_token(token)
        except ValueError:
            raise ApiResponseError(response.status) from None
        try:
            await self._storage_operation(self._storage.set, SESSION_KEY, token)
        except (SessionStorageError, asyncio.CancelledError):
            self._client.clear_token()
            raise
        if isinstance(self._client, OfflineApiClient):
            await self._client.bind(user)
        return user

    async def restore_session(self) -> User | None:
        token = await self._storage_operation(self._storage.get, SESSION_KEY)
        if token is None:
            self._client.clear_token()
            return None
        try:
            self._client.set_token(token)
        except (TypeError, ValueError):
            raise ApiHttpError(401, None) from None
        try:
            user = await self.me()
        except ApiConnectionError:
            if isinstance(self._client, OfflineApiClient):
                cached_user = await self._client.bind(None, offline=True)
                if cached_user is not None:
                    return cached_user
            raise
        if isinstance(self._client, OfflineApiClient):
            await self._client.bind(user)
        return user

    async def me(self) -> User:
        response = await self._client.request("GET", "me")
        if response.status != 200:
            raise ApiResponseError(response.status)
        return _read_user(response.body, response.status)

    async def logout(self) -> None:
        response = await self._client.request("POST", "logout")
        if response.status != 204:
            raise ApiResponseError(response.status)

    async def clear_session(self, *, purge: bool = False) -> None:
        try:
            if isinstance(self._client, OfflineApiClient):
                await self._client.forget(purge=purge)
        except (sqlite3.Error, OSError) as error:
            raise SessionStorageError("No se pudo limpiar la copia local.") from error
        finally:
            self._client.clear_token()
            await self._storage_operation(self._storage.remove, SESSION_KEY)

    @staticmethod
    async def _storage_operation(operation, *args):
        try:
            async with asyncio.timeout(6):
                return await operation(*args)
        except Exception:
            # Los detalles del plugin pueden contener datos de la llamada.
            raise SessionStorageError("No se pudo acceder al almacenamiento seguro.") from None
