import asyncio
import sqlite3
import tempfile
import threading
import unittest
from contextlib import closing
from dataclasses import asdict
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock
from urllib.parse import urlsplit

from main import SessionNavigation
from models import User
from services.api_client import ApiConnectionError, ApiError, ApiHttpError, ApiResponse
from services.auth_service import AuthService
from services.categorias_service import CategoriasService
from services.offline import LocalCopies, OfflineApiClient


class OfflineSessionTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.copies = LocalCopies(Path(temporary.name) / "inventario.sqlite3")
        self.user = User(1, "Primera cuenta", "primera@example.invalid", "administrador")
        self.token = "sesion-simulada-a"
        self.network = True
        self.denial = None
        self.malformed = False
        self.name = "Cuidado"
        self.calls = []
        self.storage = SimpleNamespace(get=AsyncMock(), set=AsyncMock(), remove=AsyncMock())
        self.storage.get.return_value = self.token
        self.client, self.auth = self.session()

    def session(self):
        client = OfflineApiClient(self.copies)
        client._send = self.send
        return client, AuthService(client, self.storage)

    def send(self, request):
        method = request.get_method()
        route = urlsplit(request.full_url).path.removeprefix("/api/v1/")
        self.calls.append((method, route))
        if not self.network:
            raise ApiConnectionError()
        if route == "login":
            return ApiResponse(200, {
                "user": asdict(self.user), "access_token": self.token, "token_type": "Bearer",
            })
        if route == "logout":
            return ApiResponse(204, None)
        if route == "me":
            return ApiResponse(200, asdict(self.user))
        if self.denial:
            raise ApiHttpError(self.denial, None)
        if route == "categorias":
            return ApiResponse(200, {"data": [
                {"id": 1, "nombre": self.name, "tipo_mascota": "Perro", "descripcion": None}
            ], "meta": {"current_page": 1, "last_page": 1, "total": 1}})
        if route == "categorias/1":
            payload = {} if self.malformed else {
                "id": 1, "nombre": self.name, "tipo_mascota": "Perro", "descripcion": None,
            }
            return ApiResponse(200, {"data": payload})
        raise ApiHttpError(404, None)

    async def login(self):
        return await self.auth.login(self.user.email, "entrada-simulada")

    async def test_download_persists_and_restores_for_matching_secure_session(self):
        await self.login()
        categories = CategoriasService(self.client)
        self.assertEqual((await categories.listar()).registros[0].nombre, "Cuidado")
        self.assertEqual((await categories.consultar(1)).nombre, "Cuidado")
        timestamp = self.client.last_sync
        self.assertIsNotNone(timestamp)

        self.network = False
        client, auth = self.session()
        self.assertEqual(await auth.restore_session(), self.user)
        self.assertFalse(client.online)
        offline_categories = CategoriasService(client)
        self.assertEqual((await offline_categories.listar()).registros[0].nombre, "Cuidado")
        self.assertEqual((await offline_categories.consultar(1)).nombre, "Cuidado")
        self.assertEqual(client.last_sync, timestamp)

        before = self.calls.copy()
        with self.assertRaises(ApiConnectionError):
            await offline_categories.eliminar(1)
        self.assertEqual(self.calls, before)
        with closing(sqlite3.connect(self.copies.path)) as db:
            self.assertNotIn(self.token, str(db.execute("SELECT * FROM accounts").fetchall()))

    async def test_reconnect_refreshes_downloads_and_an_invalid_response_keeps_last_good_data(self):
        await self.login()
        categories = CategoriasService(self.client)
        await categories.listar()
        await categories.consultar(1)
        self.network = False
        self.assertEqual((await categories.consultar(1)).nombre, "Cuidado")
        self.assertFalse(self.client.online)

        self.network = True
        self.name = "Nuevo"
        self.malformed = True
        await self.auth.me()
        self.assertTrue(await self.client.refresh_downloads())
        timestamp = self.client.last_sync
        self.network = False
        self.assertEqual((await categories.consultar(1)).nombre, "Cuidado")
        self.assertEqual((await categories.listar()).registros[0].nombre, "Nuevo")
        self.assertEqual(self.client.last_sync, timestamp)

        self.network = True
        self.malformed = False
        await self.auth.me()
        await self.client.refresh_downloads()
        self.network = False
        self.assertEqual((await categories.consultar(1)).nombre, "Nuevo")

    async def test_401_and_403_are_never_exchanged_for_cached_responses(self):
        await self.login()
        categories = CategoriasService(self.client)
        await categories.consultar(1)
        for denial in (401, 403):
            self.denial = denial
            with self.assertRaises(ApiHttpError) as error:
                await categories.consultar(1)
            self.assertEqual(error.exception.status, denial)
            self.assertTrue(self.client.online)
        self.network = False
        with self.assertRaises(ApiConnectionError):
            await categories.consultar(1)

    async def test_another_token_cannot_restore_or_read_another_accounts_copy(self):
        await self.login()
        await CategoriasService(self.client).consultar(1)
        self.storage.get.return_value = "sesion-simulada-b"
        self.network = False
        _, foreign = self.session()
        with self.assertRaises(ApiConnectionError):
            await foreign.restore_session()

        self.network = True
        self.user = User(2, "Otra cuenta", "otra@example.invalid", "empleado")
        self.token = "sesion-simulada-b"
        second_client, second_auth = self.session()
        await second_auth.login(self.user.email, "entrada-simulada")
        self.network = False
        with self.assertRaises(ApiConnectionError):
            await CategoriasService(second_client).consultar(1)

    async def test_logout_revokes_and_purges_only_the_current_accounts_data(self):
        user_a = self.user
        await self.login()
        await CategoriasService(self.client).consultar(1)
        client_b, auth_b = self.session()
        self.user = User(2, "Otra cuenta", "otra@example.invalid", "empleado")
        token_b = "sesion-simulada-b"
        self.token = token_b
        await auth_b.login(self.user.email, "entrada-simulada")
        await CategoriasService(client_b).consultar(1)
        await self.auth.logout()
        await self.auth.clear_session(purge=True)
        self.assertIn(("POST", "logout"), self.calls)
        self.assertIsNone(self.copies.restore("sesion-simulada-a"))
        self.assertEqual(self.copies.restore(token_b)[0], self.user)
        with closing(sqlite3.connect(self.copies.path)) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM copies").fetchone()[0], 1)
            self.assertNotIn(user_a.email, str(db.execute("SELECT identity FROM accounts").fetchall()))

    async def test_expiry_restores_same_dashboard_context_only_for_same_account(self):
        page = SimpleNamespace(controls=[], drawer=None, update=Mock())
        navigation = SessionNavigation(page, self.auth, self.client)
        user = await self.login()
        navigation._show_dashboard(user)
        old_dashboard = navigation.dashboard
        old_dashboard._show_section(4)
        self.assertTrue(await navigation.handle_authenticated_error(ApiHttpError(401, None)))
        self.assertIsNone(page.drawer)
        self.assertIn("ha vencido", navigation.login_screen.status.text.value)
        self.token = "sesion-simulada-rotada"
        await navigation.login(user.email, "entrada-simulada")
        self.assertIs(navigation.dashboard, old_dashboard)
        self.assertEqual(page.drawer.selected_index, 4)

        await navigation.handle_authenticated_error(ApiHttpError(401, None))
        self.user = User(2, "Otra cuenta", "otra@example.invalid", "empleado")
        self.token = "sesion-simulada-b"
        await navigation.login(self.user.email, "entrada-simulada")
        self.assertIsNot(navigation.dashboard, old_dashboard)
        self.assertEqual(navigation.dashboard._selected, 0)

    async def test_delayed_response_does_not_recreate_purged_data(self):
        await self.login()
        entered, release = threading.Event(), threading.Event()
        send = self.client._send

        def delayed(request):
            if request.get_method() == "GET":
                entered.set()
                release.wait(4)
            return send(request)

        self.client._send = delayed
        task = asyncio.create_task(CategoriasService(self.client).consultar(1))
        try:
            self.assertTrue(await asyncio.to_thread(entered.wait, 3))
            await self.auth.logout()
            await self.auth.clear_session(purge=True)
        finally:
            release.set()
        with self.assertRaises(ApiError):
            await task
        self.assertIsNone(self.copies.restore("sesion-simulada-a"))
        with closing(sqlite3.connect(self.copies.path)) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM copies").fetchone()[0], 0)
