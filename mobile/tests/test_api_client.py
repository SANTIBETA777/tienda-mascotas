import asyncio
import json
import ssl
import threading
import unittest
from email.message import Message
from io import BytesIO
from unittest.mock import patch
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qs, urlsplit
from urllib.request import HTTPSHandler
from urllib.response import addinfourl

from config import API_BASE_URL
from services.api_client import (
    ApiClient,
    ApiConnectionError,
    ApiHttpError,
    ApiResponseError,
    ApiTimeoutError,
)


BASE_URL = "https://api.example.invalid/api/v1"
BEARER_SAMPLE = "marcador-sintetico"


def http_body(body):
    return json.dumps(body).encode("utf-8")


class ApiClientTest(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.enterContext(patch("services.api_client.API_BASE_URL", BASE_URL))
        self.client = ApiClient(timeout=3)
        self.open = self.enterContext(patch.object(self.client._opener, "open"))

    def mock_response(self, status, content):
        response = addinfourl(BytesIO(content), Message(), BASE_URL, status)
        self.open.return_value = response
        self.open.side_effect = None
        return response

    def mock_http_error(self, status, content):
        self.open.side_effect = HTTPError(
            BASE_URL, status, "Error simulado", Message(), BytesIO(content)
        )

    async def test_uses_configured_base_and_keeps_pagination_and_filters(self):
        page = {
            "data": [{"id": 3, "precio": "15.50"}],
            "links": {"next": None},
            "meta": {"current_page": 2, "per_page": 10},
        }
        self.mock_response(200, http_body(page))
        response = await self.client.request(
            "GET", "/productos", params={
                "categoria_id": 4, "marca": "Café y Cía", "disponible": False,
                "page": 2, "per_page": 10,
            },
        )

        outgoing = self.open.call_args.args[0]
        parts = urlsplit(outgoing.full_url)
        self.assertEqual(parts._replace(query="").geturl(), f"{BASE_URL}/productos")
        self.assertEqual(parse_qs(parts.query), {
            "categoria_id": ["4"], "marca": ["Café y Cía"], "disponible": ["false"],
            "page": ["2"], "per_page": ["10"],
        })
        self.open.assert_called_once_with(outgoing, timeout=3)
        self.assertEqual(outgoing.get_header("Accept"), "application/json")
        self.assertIsNone(outgoing.get_header("Content-type"))
        self.assertIsNone(outgoing.data)
        self.assertEqual(outgoing.get_method(), "GET")
        self.assertEqual(response.status, 200)
        self.assertEqual(response.body, page)

    async def test_bearer_is_optional_and_can_be_cleared_in_memory(self):
        self.client.set_token(BEARER_SAMPLE)
        for authenticated, expected in (
            (True, f"Bearer {BEARER_SAMPLE}"),
            (False, None),
        ):
            with self.subTest(authenticated=authenticated):
                self.mock_response(200, b"{}")
                await self.client.request("GET", "me", authenticated=authenticated)
                self.assertEqual(self.open.call_args.args[0].get_header("Authorization"), expected)

        self.client.clear_token()
        self.mock_response(200, b"{}")
        await self.client.request("GET", "me")
        self.assertIsNone(self.open.call_args.args[0].get_header("Authorization"))

    def test_token_rejects_line_breaks_and_empty_values(self):
        for value in ("", "no\r\ninjection"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                self.client.set_token(value)
        self.open.assert_not_called()

    async def test_post_put_and_patch_send_json_and_preserve_response(self):
        payload = {"nombre": "Champú", "stock": 2, "categoria_id": 1}
        body = {"data": {"id": 9, **payload}}
        for method, endpoint, status in (
            ("POST", "productos", 201),
            ("PUT", "productos/9", 200),
            ("PATCH", "productos/9", 200),
        ):
            with self.subTest(method=method):
                self.mock_response(status, http_body(body))
                result = await self.client.request(method, endpoint, json_body=payload)
                outgoing = self.open.call_args.args[0]
                self.assertEqual(outgoing.get_method(), method)
                self.assertEqual(outgoing.full_url, f"{BASE_URL}/{endpoint}")
                self.assertEqual(outgoing.get_header("Content-type"), "application/json")
                self.assertEqual(json.loads(outgoing.data), payload)
                self.assertEqual(result.status, status)
                self.assertEqual(result.body, body)

    async def test_204_has_no_body_and_is_not_decoded(self):
        for method, endpoint in (("DELETE", "productos/9"), ("POST", "logout")):
            with self.subTest(method=method):
                incoming = self.mock_response(204, b"")
                with patch.object(incoming, "read") as read:
                    result = await self.client.request(method, endpoint)
                    read.assert_not_called()
                outgoing = self.open.call_args.args[0]
                self.assertEqual(outgoing.get_method(), method)
                self.assertIsNone(outgoing.get_header("Content-type"))
                self.assertEqual(result.status, 204)
                self.assertIsNone(result.body)

    async def test_unwrapped_objects_are_returned_unmodified(self):
        body = {"id": 3, "name": "Usuario de ejemplo", "role": "empleado"}
        self.mock_response(200, http_body(body))
        result = await self.client.request("GET", "me")
        self.assertEqual(result.body, body)

    async def test_known_http_errors_keep_status_and_message(self):
        for status, message in (
            (401, "Sin autenticar"), (403, "Acción no autorizada"),
            (404, "No encontrado"), (409, "Existe un conflicto"),
            (429, "Demasiadas peticiones"), (500, "Error del servidor"),
            (503, "Servicio no disponible"),
        ):
            with self.subTest(status=status):
                self.mock_http_error(status, http_body({"message": message}))
                with self.assertRaises(ApiHttpError) as caught:
                    await self.client.request("GET", "productos")
                self.assertEqual(caught.exception.status, status)
                self.assertEqual(caught.exception.message, message)
                self.assertEqual(caught.exception.body, {"message": message})

    async def test_422_preserves_each_field_and_message(self):
        errors = {"nombre": ["El nombre es obligatorio."], "stock": ["Debe ser un entero."]}
        body = {"message": "El nombre es obligatorio. (y 1 error más)", "errors": errors}
        self.mock_http_error(422, http_body(body))
        with self.assertRaises(ApiHttpError) as caught:
            await self.client.request("POST", "productos", json_body={})

        self.assertEqual(caught.exception.status, 422)
        self.assertEqual(caught.exception.message, body["message"])
        self.assertEqual(caught.exception.errors, errors)

    async def test_provider_results_are_preserved_in_success_and_503(self):
        partial = {"data": {"dog_ceo": [], "cataas": None}, "errores": {"cataas": "No disponible"}}
        self.mock_response(200, http_body(partial))
        result = await self.client.request("GET", "recursos-mascotas")
        self.assertEqual(result.body, partial)

        failure = {
            "data": {"dog_ceo": None, "cataas": None},
            "errores": {"dog_ceo": "No disponible", "cataas": "No disponible"},
        }
        self.mock_http_error(503, http_body(failure))
        with self.assertRaises(ApiHttpError) as caught:
            await self.client.request("GET", "recursos-mascotas")
        self.assertEqual(caught.exception.status, 503)
        self.assertEqual(caught.exception.body, failure)
        self.assertEqual(caught.exception.errors, {})

    async def test_non_json_http_error_preserves_status(self):
        self.mock_http_error(500, b"<html>Error</html>")
        with self.assertRaises(ApiHttpError) as caught:
            await self.client.request("GET", "resumen")
        self.assertEqual(caught.exception.status, 500)
        self.assertIsNone(caught.exception.body)

    async def test_invalid_or_unexpected_success_bodies_raise_response_error(self):
        for content in (b"", b"invalid", b"null", b"[]", b'"texto"', b'{"n": NaN}', b"\xff"):
            with self.subTest(content=content):
                self.mock_response(200, content)
                with self.assertRaises(ApiResponseError) as caught:
                    await self.client.request("GET", "resumen")
                self.assertEqual(caught.exception.status, 200)

    async def test_timeouts_are_distinct_from_other_connection_failures(self):
        for failure in (TimeoutError(), URLError(TimeoutError())):
            with self.subTest(failure=failure):
                self.open.side_effect = failure
                with self.assertRaises(ApiTimeoutError):
                    await self.client.request("GET", "resumen")

        for failure in (
            URLError(ConnectionRefusedError()), ConnectionResetError(),
            URLError(ssl.SSLCertVerificationError()),
        ):
            with self.subTest(failure=failure):
                self.open.side_effect = failure
                with self.assertRaises(ApiConnectionError) as caught:
                    await self.client.request("GET", "resumen")
                self.assertNotIsInstance(caught.exception, ApiTimeoutError)

    async def test_external_or_ambiguous_paths_never_reach_transport(self):
        self.client.set_token(BEARER_SAMPLE)
        for endpoint in (
            "https://outro.example.invalid/productos", "//outro.example.invalid/productos",
            "///outro.example.invalid/productos", "/%2foutro.example.invalid/productos",
            "/\\outro.example.invalid", "../productos", "productos/%2e%2e/me",
            "productos?page=2", "productos#fragmento",
        ):
            with self.subTest(endpoint=endpoint), self.assertRaises(ValueError):
                await self.client.request("GET", endpoint)
        self.open.assert_not_called()

    async def test_redirects_do_not_forward_bearer_or_repeat_requests(self):
        client = ApiClient()
        client.set_token(BEARER_SAMPLE)
        for status in (301, 302, 303, 307, 308):
            with self.subTest(status=status):
                headers = Message()
                headers["Location"] = "https://outro.example.invalid/captura"
                incoming = addinfourl(BytesIO(b"{}"), headers, BASE_URL, status)
                incoming.msg = "Redirección"
                with patch.object(HTTPSHandler, "https_open", return_value=incoming) as transport:
                    with self.assertRaises(ApiHttpError) as caught:
                        await client.request("POST", "productos", json_body={})

                self.assertEqual(caught.exception.status, status)
                transport.assert_called_once()
                self.assertEqual(transport.call_args.args[0].full_url, f"{BASE_URL}/productos")

    def test_uses_https_configuration_that_verifies_certificates(self):
        with patch("services.api_client.build_opener") as build:
            ApiClient()

        handler = next(arg for arg in build.call_args.args if isinstance(arg, HTTPSHandler))
        self.assertTrue(handler._context.check_hostname)
        self.assertEqual(handler._context.verify_mode, ssl.CERT_REQUIRED)

    async def test_async_request_does_not_block_the_event_loop(self):
        event_loop = asyncio.get_running_loop()
        loop_thread = threading.get_ident()
        started = asyncio.Event()
        release_worker = threading.Event()
        reply = self.mock_response(200, b'{"data": 4}')

        def slow_transport(*args, **kwargs):
            self.assertNotEqual(threading.get_ident(), loop_thread)
            event_loop.call_soon_threadsafe(started.set)
            if not release_worker.wait(5):
                raise TimeoutError("El bucle de eventos no pudo continuar.")
            return reply

        self.open.side_effect = slow_transport
        pending = asyncio.create_task(self.client.request("GET", "resumen"))
        try:
            await asyncio.wait_for(started.wait(), timeout=3)
            self.assertFalse(pending.done())
        finally:
            release_worker.set()
            response = await pending

        self.assertEqual(response.body, {"data": 4})

    async def test_writes_are_not_retried_after_timeout_or_server_error(self):
        for method in ("POST", "PUT", "PATCH", "DELETE"):
            with self.subTest(method=method):
                self.open.reset_mock()
                self.open.side_effect = TimeoutError()
                with self.assertRaises(ApiTimeoutError):
                    await self.client.request(method, "productos/9")
                self.open.assert_called_once()

                self.open.reset_mock()
                self.mock_http_error(503, b"{}")
                with self.assertRaises(ApiHttpError):
                    await self.client.request(method, "productos/9")
                self.open.assert_called_once()


class ConfigurationTest(unittest.TestCase):
    def test_production_base_remains_centralized_and_https(self):
        parts = urlsplit(API_BASE_URL)
        self.assertEqual(parts.scheme, "https")
        self.assertEqual(parts.path, "/api/v1")
        self.assertIsNone(parts.username)
        self.assertIsNone(parts.password)
