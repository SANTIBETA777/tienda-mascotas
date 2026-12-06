import asyncio
import unittest
from dataclasses import fields
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, create_autospec

import flet as ft
from flet_secure_storage import SecureStorage

from main import SessionNavigation
from models import User
from services.api_client import (
    ApiClient, ApiConnectionError, ApiHttpError, ApiResponse, ApiResponseError, ApiTimeoutError,
)
from services.auth_service import AuthService, SESSION_KEY, SessionStorageError
from ui.screens.login import LoginScreen


class SessionNavigationTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.page = SimpleNamespace(
            controls=[], drawer=None, update=Mock(), close_drawer=AsyncMock(), show_drawer=AsyncMock()
        )
        self.client = create_autospec(ApiClient, instance=True)
        self.storage = create_autospec(SecureStorage, instance=True)
        self.navigation = SessionNavigation(self.page, AuthService(self.client, self.storage))
        self.user = {"id": 12, "name": "Prueba", "email": "demo@example.invalid", "role": "empleado"}
        self.storage.get.return_value = "referencia-simulada"

    async def restore_valid_session(self):
        self.client.request.return_value = ApiResponse(200, self.user)
        await self.navigation.restore()

    async def test_unauthenticated_start_shows_login_without_any_api_request(self):
        self.storage.get.return_value = None
        await self.navigation.restore()
        self.assertIsInstance(self.navigation.login_screen, LoginScreen)
        self.assertTrue(self.navigation.login_screen.password.password)
        self.assertIsNone(self.page.drawer)
        self.client.request.assert_not_awaited()

    async def test_successful_login_replaces_form_with_dashboard(self):
        self.storage.get.return_value = None
        await self.navigation.restore()
        screen = self.navigation.login_screen
        screen.email.value = self.user["email"]
        screen.password.value = "entrada-simulada"
        self.client.request.return_value = ApiResponse(
            200, {"user": self.user, "access_token": "referencia-simulada", "token_type": "Bearer"}
        )
        await screen.submit()

        self.assertEqual(self.navigation.user, User(**self.user))
        self.assertIsNone(self.navigation.login_screen)
        self.assertEqual(screen.password.value, "")
        self.assertIsInstance(self.page.drawer, ft.NavigationDrawer)

    async def test_authenticated_401_clears_storage_memory_and_returns_to_login(self):
        self.client.request.side_effect = ApiHttpError(401, None)
        await self.navigation.restore()
        self.client.clear_token.assert_called_once()
        self.storage.remove.assert_awaited_once_with(SESSION_KEY)
        self.assertIsNone(self.navigation.dashboard)
        self.assertIsNone(self.navigation.user)
        self.assertIsNone(self.page.drawer)
        self.assertIn("ha vencido", self.navigation.login_screen.status.text.value)

    async def test_restore_failure_keeps_token_but_never_opens_dashboard_until_retry(self):
        for error in (ApiConnectionError(), ApiTimeoutError(), ApiHttpError(503, None)):
            with self.subTest(error=type(error)):
                self.client.request.side_effect = error
                await self.navigation.restore()
                retry = self.page.controls[0].content.content.controls[-1]
                self.assertTrue(retry.visible)
                self.assertIsNone(self.navigation.user)
                self.assertIsNone(self.navigation.dashboard)
                self.storage.remove.assert_not_awaited()
        self.client.request.side_effect = None
        self.client.request.return_value = ApiResponse(200, self.user)
        await retry.on_click(None)
        self.assertEqual(self.navigation.user.role, "empleado")

    async def test_storage_read_failure_has_visible_retry_and_no_authentication(self):
        self.storage.get.side_effect = RuntimeError("detalle interno")
        await self.navigation.restore()
        controls = self.page.controls[0].content.content.controls
        self.assertIn("almacenamiento seguro", controls[1].controls[1].value)
        self.assertTrue(controls[-1].visible)
        self.assertIsNone(self.page.drawer)
        self.client.request.assert_not_awaited()

    async def test_drawer_options_and_permissions_follow_real_roles(self):
        allowed = {
            "administrador": ("crear", "crear", "registrar", "eliminar"),
            "empleado": ("consultar productos", "consultar categorías", "registrar", "consultar movimientos"),
        }
        for role, permissions in allowed.items():
            with self.subTest(role=role):
                self.user["role"] = role
                await self.restore_valid_session()
                dashboard = self.navigation.dashboard
                self.assertEqual(
                    [item.label for item in dashboard.drawer.controls if isinstance(item, ft.NavigationDrawerDestination)],
                    ["Dashboard", "Productos", "Categorías", "Inventario", "Historial", "Cerrar sesión"],
                )
                await dashboard.open_menu(None)
                for index, permission in enumerate(permissions, start=1):
                    dashboard.drawer.selected_index = index
                    await dashboard.select(SimpleNamespace(control=dashboard.drawer))
                    self.assertIn("Pendiente", dashboard.content.controls[1].value)
                    self.assertIn(permission, dashboard.content.controls[2].value)
                    if role == "empleado":
                        self.assertNotIn("eliminar", dashboard.content.controls[2].value)

    async def test_drawer_logout_calls_api_then_clears_and_navigates(self):
        await self.restore_valid_session()
        drawer = self.page.drawer
        self.client.request.return_value = ApiResponse(204, None)
        drawer.selected_index = 5
        await self.navigation.dashboard.select(SimpleNamespace(control=drawer))
        self.client.request.assert_awaited_with("POST", "logout")
        self.storage.remove.assert_awaited_once_with(SESSION_KEY)
        self.assertIsNone(self.navigation.user)
        self.assertIsNone(self.page.drawer)
        self.assertIn("Sesión cerrada", self.navigation.login_screen.status.text.value)

    async def test_offline_logout_keeps_session_and_offers_manual_retry(self):
        await self.restore_valid_session()
        self.client.request.side_effect = ApiConnectionError()
        await self.navigation.logout()
        dashboard = self.navigation.dashboard
        self.assertTrue(dashboard.retry.visible)
        self.assertIn("No se pudo confirmar", dashboard.status.text.value)
        self.storage.remove.assert_not_awaited()
        self.assertEqual(self.navigation.user.role, "empleado")
        self.client.request.side_effect = None
        self.client.request.return_value = ApiResponse(204, None)
        await dashboard.retry_logout(None)
        self.assertIsNone(self.navigation.dashboard)

    async def test_logout_401_clears_session_even_when_native_removal_needs_retry(self):
        await self.restore_valid_session()
        self.client.request.side_effect = ApiHttpError(401, None)
        self.storage.remove.side_effect = RuntimeError()
        await self.navigation.logout()
        self.client.clear_token.assert_called_once()
        login = self.navigation.login_screen
        self.assertIsNone(self.page.drawer)
        self.assertIsNone(self.navigation.user)
        self.assertTrue(login.button.disabled)
        self.assertIn("No se pudo limpiar", login.status.text.value)
        self.storage.remove.side_effect = None
        await login.control.content.controls[-1].on_click(None)
        self.assertFalse(self.navigation.login_screen.button.disabled)

    async def test_logout_403_shows_permission_error_without_offering_retry(self):
        await self.restore_valid_session()
        self.client.request.side_effect = ApiHttpError(403, None)
        await self.navigation.logout()
        self.assertIn("permiso", self.navigation.dashboard.status.text.value)
        self.assertFalse(self.navigation.dashboard.retry.visible)
        self.storage.remove.assert_not_awaited()


class LoginScreenTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.submit = AsyncMock()
        self.screen = LoginScreen(self.submit, Mock())

    def fill_form(self):
        self.screen.email.value = "demo@example.invalid"
        self.screen.password.value = "entrada-simulada"

    async def test_local_errors_stop_submission(self):
        await self.screen.submit()
        self.submit.assert_not_awaited()
        self.assertIn("error", {field.name for field in fields(ft.TextField)})
        self.assertTrue(self.screen.email.error)
        self.assertTrue(self.screen.password.error)

    async def test_loading_and_duplicate_submission_guard(self):
        started = asyncio.Event()
        completed = asyncio.Event()

        async def slow_login(*args):
            started.set()
            await completed.wait()

        self.submit.side_effect = slow_login
        self.fill_form()
        first_request = asyncio.create_task(self.screen.submit())
        try:
            await asyncio.wait_for(started.wait(), timeout=3)
            self.assertTrue(self.screen.status.progress.visible)
            self.assertTrue(self.screen.button.disabled)
            await self.screen.submit()
            self.submit.assert_awaited_once()
        finally:
            completed.set()
            await first_request
        self.assertFalse(self.screen.button.disabled)
        self.assertEqual(self.screen.password.value, "")

    async def test_422_errors_appear_on_matching_fields(self):
        self.fill_form()
        self.submit.side_effect = ApiHttpError(422, {"errors": {
            "email": ["El correo o la contraseña son incorrectos."],
            "password": ["Primer mensaje.", "Segundo mensaje."],
        }})
        await self.screen.submit()
        self.assertIn("incorrectos", self.screen.email.error)
        self.assertEqual(self.screen.password.error, "Primer mensaje.\nSegundo mensaje.")
        self.assertFalse(self.screen.status.progress.visible)

    async def test_status_specific_messages_do_not_show_internal_details(self):
        for error, message in (
            (ApiHttpError(401, {"message": "detalle interno"}), "correo y contraseña"),
            (ApiHttpError(403, None), "permiso"),
            (ApiHttpError(429, None), "demasiados intentos"),
            (ApiHttpError(500, None), "no está disponible"),
            (ApiHttpError(503, None), "no está disponible"),
            (ApiTimeoutError(), "tardó demasiado"),
            (ApiConnectionError(), "conectar"),
            (ApiResponseError(200), "inesperada"),
            (SessionStorageError("detalle interno"), "almacenamiento seguro"),
        ):
            with self.subTest(error=type(error), message=message):
                self.fill_form()
                self.submit.side_effect = error
                await self.screen.submit()
                self.assertIn(message, self.screen.status.text.value)
                self.assertNotIn("detalle interno", self.screen.status.text.value)
                self.assertEqual(self.screen.button.content, "Reintentar")
                self.assertEqual(self.screen.password.value, "")
