"""Formulario de inicio de sesión."""

from collections.abc import Awaitable, Callable

import flet as ft

from services.api_client import ApiError, ApiHttpError
from services.auth_service import SessionStorageError
from ui.components import StatusMessage, session_error_message
from ui.styles import icon_tile, surface
from validators import validate_login


class LoginScreen:
    def __init__(
        self,
        submit_login: Callable[[str, str], Awaitable[None]],
        refresh: Callable[[], None],
        message: str = "",
        retry_cleanup: Callable[[ft.Event], Awaitable[None]] | None = None,
    ) -> None:
        self._submit_login = submit_login
        self._refresh = refresh
        self._busy = False
        self._cleanup_required = retry_cleanup is not None
        self.email = ft.TextField(
            label="Correo electrónico", keyboard_type=ft.KeyboardType.EMAIL,
            autocorrect=False, error_max_lines=3, on_submit=self.submit, prefix_icon=ft.Icons.MAIL_OUTLINE,
        )
        self.password = ft.TextField(
            label="Contraseña", password=True, autocorrect=False,
            error_max_lines=3, on_submit=self.submit, prefix_icon=ft.Icons.LOCK_OUTLINE,
        )
        self.button = ft.FilledButton("Iniciar sesión", height=48, on_click=self.submit)
        self.status = StatusMessage()
        signed_out = message == "Sesión cerrada."
        self.status.show(message, error=bool(message) and not signed_out, success=signed_out)
        controls = [
            ft.Container(
                ft.Column([
                    icon_tile(ft.Icons.PETS, size=54),
                    ft.Text("Tienda de Mascotas", size=26, weight=ft.FontWeight.W_700,
                            color=ft.Colors.ON_PRIMARY_CONTAINER, text_align=ft.TextAlign.CENTER),
                    ft.Text("Accede al catálogo y al inventario con tu cuenta.",
                            color=ft.Colors.ON_PRIMARY_CONTAINER, text_align=ft.TextAlign.CENTER),
                ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=6),
                bgcolor=ft.Colors.PRIMARY_CONTAINER, border_radius=16, padding=16,
            ),
            self.email, self.password, self.button, self.status.control,
        ]
        if retry_cleanup is not None:
            self.button.disabled = self.email.disabled = self.password.disabled = True
            controls.append(ft.TextButton("Reintentar limpieza", on_click=retry_cleanup))
        self.control = surface(
            ft.Column(controls, spacing=16, horizontal_alignment=ft.CrossAxisAlignment.STRETCH),
            width=460, padding=18, margin=ft.Margin.symmetric(horizontal=8, vertical=28),
        )

    async def submit(self, _event: ft.Event | None = None) -> None:
        if self._busy or self._cleanup_required:
            return
        email = (self.email.value or "").strip()
        password = self.password.value or ""
        errors = validate_login(email, password)
        self.email.error = errors.get("email")
        self.password.error = errors.get("password")
        if errors:
            self.status.show()
            self._refresh()
            return

        self._set_busy(True)
        self.status.show("Iniciando sesión…", busy=True)
        self._refresh()
        try:
            await self._submit_login(email, password)
        except (ApiError, SessionStorageError) as error:
            self._show_error(error)
        finally:
            self.password.value = ""
            self._set_busy(False)
            self._refresh()

    def _set_busy(self, busy: bool) -> None:
        self._busy = busy
        self.button.disabled = busy
        self.email.disabled = busy
        self.password.disabled = busy

    def _show_error(self, error: Exception) -> None:
        message = session_error_message(error)
        if isinstance(error, ApiHttpError):
            if error.status == 401:
                message = "No se pudo iniciar sesión. Revisa tu correo y contraseña."
            if error.status == 422:
                for key, control in (("email", self.email), ("password", self.password)):
                    field_messages = error.errors.get(key)
                    if isinstance(field_messages, list):
                        control.error = "\n".join(
                            entry for entry in field_messages if isinstance(entry, str)
                        ) or None
        self.status.show(message, error=True)
        self.button.content = "Reintentar"
