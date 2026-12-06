import unittest
from unittest.mock import create_autospec

from flet_secure_storage import SecureStorage

from models import User
from services.api_client import ApiClient, ApiConnectionError, ApiHttpError, ApiResponse, ApiResponseError
from services.auth_service import AuthService, DEVICE_NAME, SESSION_KEY, SessionStorageError


class AuthServiceTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.client = create_autospec(ApiClient, instance=True)
        self.storage = create_autospec(SecureStorage, instance=True)
        self.auth = AuthService(self.client, self.storage)
        self.user = {"id": 12, "name": "Prueba", "email": "demo@example.invalid", "role": "empleado"}
        self.marker = "marcador-local-de-prueba"

    async def test_login_sends_contract_and_persists_only_the_bearer(self):
        self.client.request.return_value = ApiResponse(
            200, {"user": self.user, "access_token": self.marker, "token_type": "Bearer"}
        )
        result = await self.auth.login(self.user["email"], "entrada-simulada")

        self.assertEqual(result, User(**self.user))
        self.client.request.assert_awaited_once_with(
            "POST", "login", authenticated=False,
            json_body={"email": self.user["email"], "password": "entrada-simulada", "device_name": DEVICE_NAME},
        )
        self.client.set_token.assert_called_once_with(self.marker)
        self.storage.set.assert_awaited_once_with(SESSION_KEY, self.marker)

    async def test_rejected_login_leaves_storage_untouched(self):
        for status in (401, 422):
            with self.subTest(status=status):
                error = ApiHttpError(status, {"errors": {"email": ["No coincide."]}})
                self.client.request.side_effect = error
                with self.assertRaises(ApiHttpError) as caught:
                    await self.auth.login(self.user["email"], "entrada-simulada")
                self.assertIs(caught.exception, error)
        self.client.set_token.assert_not_called()
        self.storage.set.assert_not_awaited()

    async def test_login_rejects_unexpected_contract(self):
        for response in (
            ApiResponse(201, {}),
            ApiResponse(200, {"user": self.user, "access_token": self.marker}),
            ApiResponse(200, {"user": self.user, "access_token": 123, "token_type": "Bearer"}),
            ApiResponse(200, {"user": {"id": 1}, "access_token": self.marker, "token_type": "Bearer"}),
        ):
            with self.subTest(response=response):
                self.client.request.return_value = response
                with self.assertRaises(ApiResponseError):
                    await self.auth.login(self.user["email"], "entrada-simulada")
        self.storage.set.assert_not_awaited()

    async def test_login_fails_closed_when_token_cannot_be_saved(self):
        self.client.request.return_value = ApiResponse(
            200, {"user": self.user, "access_token": self.marker, "token_type": "Bearer"}
        )
        self.storage.set.side_effect = RuntimeError("diagnóstico del plugin")
        with self.assertRaises(SessionStorageError) as caught:
            await self.auth.login(self.user["email"], "entrada-simulada")
        self.assertNotIn("diagnóstico", str(caught.exception))
        self.client.clear_token.assert_called_once()

    async def test_restore_uses_me_to_get_the_user_and_role(self):
        for role in ("administrador", "empleado"):
            self.storage.reset_mock()
            self.client.reset_mock()
            self.storage.get.return_value = self.marker
            self.client.request.return_value = ApiResponse(200, {**self.user, "role": role})
            with self.subTest(role=role):
                self.assertEqual((await self.auth.restore_session()).role, role)
                self.storage.get.assert_awaited_once_with(SESSION_KEY)
                self.client.set_token.assert_called_once_with(self.marker)
                self.client.request.assert_awaited_once_with("GET", "me")

    async def test_restore_without_token_does_not_call_api(self):
        self.storage.get.return_value = None
        self.assertIsNone(await self.auth.restore_session())
        self.client.request.assert_not_awaited()

    async def test_restore_rejects_unknown_role_and_does_not_remove_token_on_network_failure(self):
        self.storage.get.return_value = self.marker
        self.client.request.return_value = ApiResponse(200, {**self.user, "role": "desconocido"})
        with self.assertRaises(ApiResponseError):
            await self.auth.restore_session()
        self.client.request.side_effect = ApiConnectionError()
        with self.assertRaises(ApiConnectionError):
            await self.auth.restore_session()
        self.storage.remove.assert_not_awaited()

    async def test_storage_read_failure_stops_restore_before_http(self):
        self.storage.get.side_effect = RuntimeError()
        with self.assertRaises(SessionStorageError):
            await self.auth.restore_session()
        self.client.request.assert_not_awaited()

    async def test_invalid_stored_token_is_treated_as_an_expired_session(self):
        self.storage.get.return_value = self.marker
        self.client.set_token.side_effect = ValueError()
        with self.assertRaises(ApiHttpError) as caught:
            await self.auth.restore_session()
        self.assertEqual(caught.exception.status, 401)
        self.client.request.assert_not_awaited()

    async def test_logout_requires_confirmation_and_cleanup_is_explicit(self):
        self.client.request.return_value = ApiResponse(200, {})
        with self.assertRaises(ApiResponseError):
            await self.auth.logout()
        self.storage.remove.assert_not_awaited()
        self.client.request.reset_mock()
        self.client.request.return_value = ApiResponse(204, None)
        await self.auth.logout()
        self.client.request.assert_awaited_once_with("POST", "logout")
        await self.auth.clear_session()
        self.client.clear_token.assert_called_once()
        self.storage.remove.assert_awaited_once_with(SESSION_KEY)

    async def test_logout_offline_keeps_the_token_and_does_not_retry(self):
        self.client.request.side_effect = ApiConnectionError()
        with self.assertRaises(ApiConnectionError):
            await self.auth.logout()
        self.client.request.assert_awaited_once()
        self.client.clear_token.assert_not_called()
        self.storage.remove.assert_not_awaited()

    async def test_clear_session_forgets_bearer_even_if_storage_removal_fails(self):
        self.storage.remove.side_effect = RuntimeError()
        with self.assertRaises(SessionStorageError):
            await self.auth.clear_session()
        self.client.clear_token.assert_called_once()
