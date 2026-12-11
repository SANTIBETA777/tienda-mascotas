"""Copia local de lecturas autenticadas del contrato REST v1."""
import asyncio
import hashlib
import json
import os
import re
import sqlite3
from collections import deque
from collections.abc import Callable, Iterator, Mapping
from contextlib import closing, contextmanager
from contextvars import ContextVar
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import parse_qsl, unquote, urlsplit

from config import API_BASE_URL
from models import Categoria, Movimiento, Pagina, Producto, RecursosMascotas, ResumenInventario, User
from services.api_client import ApiClient, ApiConnectionError, ApiError, ApiHttpError, ApiResponse, HttpMethod, JsonObject, QueryValue

_live_reads: ContextVar[bool] = ContextVar("live_reads", default=False)


@contextmanager
def require_live_reads() -> Iterator[None]:
    """Pide datos al servidor aunque haya una copia local."""
    previous = _live_reads.set(True)
    try:
        yield
    finally:
        _live_reads.reset(previous)


def cache_path() -> Path:
    directory = os.getenv("FLET_APP_STORAGE_DATA")
    if directory:
        return Path(directory) / "inventario.sqlite3"
    return Path(os.getenv("LOCALAPPDATA") or Path.home() / ".local/share") / "TiendaMascotas/inventario.sqlite3"


def _scope(user: User) -> str:
    return f"{API_BASE_URL}:{user.id}:{user.role}"


def _fingerprint(token: str) -> str:
    return hashlib.sha256(f"{API_BASE_URL}\0{token}".encode()).hexdigest()


class LocalCopies:
    def __init__(self, path: Path) -> None:
        self.path = path

    @contextmanager
    def _db(self) -> Iterator[sqlite3.Connection]:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(self.path, timeout=2)) as db, db:
            db.execute("PRAGMA foreign_keys = ON")
            db.execute("PRAGMA secure_delete = ON")
            db.execute("""CREATE TABLE IF NOT EXISTS accounts (
                scope TEXT PRIMARY KEY, identity TEXT NOT NULL, fingerprint TEXT UNIQUE,
                last_sync TEXT
            )""")
            db.execute("""CREATE TABLE IF NOT EXISTS copies (
                scope TEXT REFERENCES accounts(scope) ON DELETE CASCADE,
                request TEXT, payload TEXT NOT NULL, PRIMARY KEY (scope, request)
            )""")
            yield db

    def bind(self, user: User, token: str) -> str | None:
        identity = json.dumps([user.id, user.name, user.email, user.role])
        scope = _scope(user)
        with self._db() as db:
            db.execute("UPDATE accounts SET fingerprint = NULL WHERE fingerprint = ?", (_fingerprint(token),))
            db.execute("""INSERT INTO accounts (scope, identity, fingerprint) VALUES (?, ?, ?)
                ON CONFLICT(scope) DO UPDATE SET identity = excluded.identity, fingerprint = excluded.fingerprint
            """, (scope, identity, _fingerprint(token)))
            return db.execute("SELECT last_sync FROM accounts WHERE scope = ?", (scope,)).fetchone()[0]

    def restore(self, token: str) -> tuple[User, str] | None:
        with self._db() as db:
            row = db.execute("SELECT identity, last_sync FROM accounts WHERE fingerprint = ?", (_fingerprint(token),)).fetchone()
        if row and row[1]:
            return User(*json.loads(row[0])), row[1]
        return None

    def read(self, scope: str, request: str) -> JsonObject | None:
        with self._db() as db:
            row = db.execute("SELECT payload FROM copies WHERE scope = ? AND request = ?", (scope, request)).fetchone()
        return json.loads(row[0]) if row else None

    def save(self, scope: str, request: str, body: JsonObject) -> str:
        timestamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with self._db() as db:
            db.execute("""INSERT INTO copies (scope, request, payload) VALUES (?, ?, ?)
                ON CONFLICT(scope, request) DO UPDATE SET payload = excluded.payload
            """, (scope, request, json.dumps(body, ensure_ascii=False, allow_nan=False)))
            db.execute("UPDATE accounts SET last_sync = ? WHERE scope = ?", (timestamp, scope))
        return timestamp

    def queries(self, scope: str) -> list[str]:
        with self._db() as db:
            return [row[0] for row in db.execute("SELECT request FROM copies WHERE scope = ? ORDER BY request", (scope,))]

    def remove_copy(self, scope: str, request: str) -> None:
        with self._db() as db:
            db.execute("DELETE FROM copies WHERE scope = ? AND request = ?", (scope, request))

    def forget(self, token: str | None, user: User | None, purge: bool) -> None:
        if token is None and user is None:
            return
        with self._db() as db:
            if purge and user is not None:
                stem = f"{API_BASE_URL}:{user.id}:"
                db.execute("DELETE FROM accounts WHERE substr(scope, 1, ?) = ?", (len(stem), stem))
            elif token is not None:
                db.execute("UPDATE accounts SET fingerprint = NULL WHERE fingerprint = ?", (_fingerprint(token),))


_catalog = {"categorias": Categoria, "productos": Producto, "movimientos-inventario": Movimiento}


def _valid_read(endpoint: str, body: JsonObject) -> bool:
    resource, separator, _ = endpoint.partition("/")
    try:
        if resource in _catalog:
            decode = _catalog[resource].from_json
            if separator:
                decode(body.get("data"))
            else:
                Pagina.from_json(body, decode)
        elif resource == "resumen":
            ResumenInventario.from_json(body.get("data"))
        else:
            resources = RecursosMascotas.from_json(body)
            return resources.razas is not None or resources.gato is not None
    except ValueError:
        return False
    return True


class OfflineApiClient(ApiClient):
    def __init__(self, copies: LocalCopies) -> None:
        super().__init__()
        self.copies = copies
        self.user: User | None = None
        self.online: bool | None = None
        self.last_sync: str | None = None
        self.storage_ok = True
        self.on_status: Callable[[], None] = lambda: None
        self._lock = asyncio.Lock()
        self._session = 0
        self._recovering = False
        self._refresh: deque[str] = deque()
        self._cleanup: tuple[str | None, User | None, bool] | None = None

    async def bind(self, user: User | None, *, offline: bool = False) -> User | None:
        async with self._lock:
            token = self._token
            if token is None:
                return None
            try:
                if offline:
                    cached = await asyncio.to_thread(self.copies.restore, token)
                    if cached is None:
                        return None
                    user, timestamp = cached
                elif user is not None:
                    timestamp = await asyncio.to_thread(self.copies.bind, user, token)
                else:
                    return None
                self.storage_ok = True
            except (sqlite3.Error, OSError, ValueError, TypeError):
                self.storage_ok = False
                if offline:
                    return None
                timestamp = None
            self._session += 1
            self.user, self.last_sync = user, timestamp
            self._refresh.clear()
            self._recovering = False
            self._network(not offline)
            return user

    async def forget(self, *, purge: bool) -> None:
        async with self._lock:
            self._cleanup = self._cleanup or (self._token, self.user, purge)
            self._session += 1
            self.user = self.online = self.last_sync = None
            self._recovering = False
            self._refresh.clear()
            await asyncio.to_thread(self.copies.forget, *self._cleanup)
            self._cleanup = None

    def _network(self, online: bool) -> None:
        if self.online is not online:
            self._recovering |= self.online is False and online and self.user is not None
            self.online = online
            self.on_status()

    async def request(
        self, method: HttpMethod, endpoint: str, *, params: Mapping[str, QueryValue] | None = None,
        json_body: JsonObject | None = None, authenticated: bool = True,
    ) -> ApiResponse:
        session, token, user = self._session, self._token, self.user
        route = unquote(endpoint).strip("/")
        use_copy = not _live_reads.get()
        key = None
        if token and user and authenticated and method == "GET" and re.fullmatch(
            r"(?:categorias|productos|movimientos-inventario)(?:/\d+)?|resumen|recursos-mascotas", route,
        ):
            key = self._build_url(route, dict(sorted(params.items())) if params else None)
        error = ApiConnectionError("Sin conexión. La consulta aún no tiene una copia local.")
        if self.online is False:
            if use_copy and key and user:
                return await self._read(session, _scope(user), key, error)
            if user and authenticated and method != "GET" and route != "logout":
                raise ApiConnectionError("Conéctate para guardar los cambios.")
        try:
            response = await super().request(method, endpoint, params=params, json_body=json_body, authenticated=authenticated)
        except ApiConnectionError as failure:
            self._check_session(session, token)
            self._network(False)
            if use_copy and key and user:
                return await self._read(session, _scope(user), key, error)
            raise failure
        except ApiHttpError as failure:
            self._check_session(session, token)
            self._network(True)
            if key and user and failure.status in (403, 404):
                async with self._lock:
                    self._check_session(session, token)
                    await self._write(self.copies.remove_copy, _scope(user), key)
            raise failure
        self._check_session(session, token)
        self._network(True)
        if (use_copy and key and user and response.status == 200 and response.body is not None
                and _valid_read(route, response.body)):
            async with self._lock:
                self._check_session(session, token)
                timestamp = await self._write(self.copies.save, _scope(user), key, response.body)
                if timestamp is not None:
                    self.last_sync = timestamp
                    self.on_status()
        return response

    def _check_session(self, session: int, token: str | None) -> None:
        if session != self._session or token != self._token:
            raise ApiError("La sesión cambió durante la consulta.")

    async def _write(self, operation, *args):
        try:
            value = await asyncio.to_thread(operation, *args)
        except (sqlite3.Error, OSError, ValueError):
            self.storage_ok = False
            self.on_status()
            return None
        if not self.storage_ok:
            self.storage_ok = True
            self.on_status()
        return value

    async def _read(self, session: int, scope: str, key: str, error: ApiConnectionError) -> ApiResponse:
        payload = await self._write(self.copies.read, scope, key)
        if session != self._session or self.user is None:
            raise ApiError("La sesión cambió durante la consulta.")
        if payload is None:
            raise error
        return ApiResponse(200, payload)

    async def refresh_downloads(self, limit: int = 5) -> bool:
        """Revalida lecturas anteriores por lotes después de recuperar la red."""
        if not self.online or self.user is None:
            return False
        session = self._session
        recovered = self._recovering
        if recovered:
            keys = await self._write(self.copies.queries, _scope(self.user))
            if session != self._session:
                return False
            self._refresh = deque(keys or ())
            self._recovering = False
        for _ in range(min(limit, len(self._refresh))):
            key = self._refresh.popleft()
            parts = urlsplit(key.removeprefix(API_BASE_URL.rstrip("/") + "/"))
            try:
                await self.request("GET", parts.path, params=dict(parse_qsl(parts.query, keep_blank_values=True)))
            except ApiHttpError as error:
                if error.status == 401:
                    raise
                if error.status == 429:
                    if session == self._session:
                        self._refresh.appendleft(key)
                    break
            except ApiError:
                pass
            if session != self._session or not self.online:
                break
        return recovered and session == self._session and self.online is True
