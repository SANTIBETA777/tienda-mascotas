"""Indicadores y mensajes reutilizables."""

from collections.abc import Awaitable, Callable, Mapping

import flet as ft

from models import Movimiento, Producto
from services.api_client import ApiConnectionError, ApiError, ApiHttpError, ApiResponseError, ApiTimeoutError
from services.auth_service import SessionStorageError
from ui.styles import confirmation_dialog, icon_tile, section_title, surface
from validators import validate_movimiento

type ErrorControl = ft.TextField | ft.Dropdown | ft.Text


class StatusMessage:
    def __init__(self) -> None:
        self.progress = ft.ProgressRing(width=18, height=18, stroke_width=2, visible=False)
        self.icon = ft.Icon(ft.Icons.ERROR_OUTLINE, size=18, color=ft.Colors.ERROR, visible=False)
        self.text = ft.Text(visible=False, expand=True, weight=ft.FontWeight.W_500)
        self.control = ft.Row([self.progress, self.text, self.icon], spacing=10, visible=False)

    def show(self, message: str = "", *, busy: bool = False, error: bool = False, success: bool = False) -> None:
        self.progress.visible = busy
        self.text.value = message
        self.text.visible = bool(message)
        color = ft.Colors.ERROR if error else ft.Colors.PRIMARY if success else ft.Colors.ON_SURFACE_VARIANT
        self.text.color = self.icon.color = color
        self.icon.icon = ft.Icons.CHECK_CIRCLE_OUTLINE if success else ft.Icons.ERROR_OUTLINE
        self.icon.visible = (error or success) and bool(message)
        self.control.visible = busy or bool(message)


def notice(message: str, icon: ft.Icons, color: ft.Colors) -> ft.Row:
    return ft.Row([icon_tile(icon, size=34, color=color), ft.Text(message, color=color, expand=True)], spacing=12)


class SuccessMessage:
    def __init__(self) -> None:
        self.text = ft.Text(visible=False, color=ft.Colors.SECONDARY, expand=True, weight=ft.FontWeight.W_500)
        self.control = ft.Row([
            ft.Icon(ft.Icons.CHECK_CIRCLE_OUTLINE, size=18, color=ft.Colors.SECONDARY),
            self.text,
        ], visible=False)

    def show(self, message: str = "") -> None:
        self.text.value = message
        self.text.visible = self.control.visible = bool(message)


def session_error_message(error: Exception) -> str:
    if isinstance(error, ApiHttpError):
        messages = {
            401: "La sesión no es válida o ha vencido.",
            403: "Tu rol no tiene permiso para esta acción.",
            404: "El registro solicitado ya no existe.",
            409: "La operación entra en conflicto con los datos actuales.",
            422: "Revisa los datos ingresados.",
            429: "Hubo demasiados intentos. Espera antes de reintentar.",
        }
        if error.status in messages:
            return messages[error.status]
        if error.status >= 500:
            return "El servidor no está disponible en este momento."
    if isinstance(error, ApiTimeoutError):
        return "El servidor tardó demasiado en responder."
    if isinstance(error, ApiConnectionError):
        return "No fue posible conectar con el servidor."
    if isinstance(error, ApiResponseError):
        return "El servidor devolvió una respuesta inesperada."
    if isinstance(error, SessionStorageError):
        return "No se pudo acceder al almacenamiento seguro."
    return "No se pudo completar la solicitud."


def opciones_productos(productos: tuple[Producto, ...]) -> list[ft.DropdownOption]:
    return [ft.DropdownOption(key=str(producto.id), text=f"{producto.nombre} (#{producto.id})") for producto in productos]


def opciones_movimiento() -> list[ft.DropdownOption]:
    return [ft.DropdownOption(key=key, text=key.capitalize()) for key in ("entrada", "salida")]


def show_field_errors(
    fields: Mapping[str, ErrorControl], errors: Mapping[str, str],
) -> None:
    for name, control in fields.items():
        if isinstance(control, ft.Dropdown):
            control.error_text = errors.get(name)
        elif isinstance(control, ft.Text):
            control.value = errors.get(name, "")
            control.visible = bool(control.value)
        else:
            control.error = errors.get(name)


class FormularioMovimiento:
    def __init__(
        self, productos: tuple[Producto, ...], *, movimiento: Movimiento | None = None,
        producto_id: int | None = None, tipo: str | None = None,
    ) -> None:
        if movimiento is not None:
            producto_id, tipo = movimiento.producto_id, movimiento.tipo
        self._productos = {producto.id for producto in productos}
        self.fields = {
            "producto_id": ft.Dropdown(
                label="Producto", options=opciones_productos(productos),
                value=str(producto_id) if producto_id in self._productos else None, expanded_insets=0,
            ),
            "tipo": ft.Dropdown(label="Tipo", value=tipo, options=opciones_movimiento(), expanded_insets=0),
            "cantidad": ft.TextField(
                label="Cantidad", value=str(movimiento.cantidad) if movimiento else "",
                keyboard_type=ft.KeyboardType.NUMBER, error_max_lines=3,
            ),
            "motivo": ft.TextField(
                label="Motivo", value=movimiento.motivo if movimiento else "",
                multiline=True, error_max_lines=3,
            ),
        }

    def datos(self) -> dict[str, str | int] | None:
        payload, errors = validate_movimiento(
            {name: control.value for name, control in self.fields.items()}, self._productos,
        )
        show_field_errors(self.fields, errors)
        return payload if not errors else None


class InventoryPanel:
    def __init__(
        self, page: ft.Page, title: str, handle_session_error: Callable[[Exception], Awaitable[bool]],
        *, icon: ft.Icons,
    ) -> None:
        self._page = page
        self._handle_session_error = handle_session_error
        self._dialog: ft.AlertDialog | None = None
        self._retry: Callable[[], Awaitable[None]] | None = None
        self.busy = False
        self.status = StatusMessage()
        self.success = SuccessMessage()
        self.resultado = self.success.text
        self.reintentar = ft.TextButton("Reintentar consulta", on_click=self.retry, visible=False)
        self.body = ft.Column(spacing=12, horizontal_alignment=ft.CrossAxisAlignment.STRETCH)
        self.control = ft.Column([
            section_title(title, icon, large=True),
            self.status.control, self.success.control, self.reintentar, surface(self.body),
        ], spacing=14, horizontal_alignment=ft.CrossAxisAlignment.STRETCH)

    async def retry(self, _event: ft.Event | None = None) -> None:
        if self._retry is not None:
            await self._retry()

    def reset_status(self) -> None:
        self.status.show()
        self._set_retry(None)

    def _set_retry(self, retry: Callable[[], Awaitable[None]] | None) -> None:
        self._retry = retry
        self.reintentar.visible = retry is not None

    async def run(
        self, operation: Callable[[], Awaitable[None]], message: str, *,
        retry: Callable[[], Awaitable[None]] | None = None,
        fields: Mapping[str, ErrorControl] | None = None,
    ) -> None:
        if self.busy:
            return
        self._start(message)
        try:
            await operation()
        except ApiError as error:
            await self._show_error(error, retry=retry, fields=fields)
        else:
            self.status.show()
        finally:
            self._finish()

    def confirm(
        self, title: str, message: str, action: Callable[[], Awaitable[object]],
        refresh: Callable[[], Awaitable[None]], retry: Callable[[], Awaitable[None]], success: str,
        *, fields: Mapping[str, ErrorControl] | None = None,
        invalidate: Callable[[], None],
    ) -> None:
        if self.busy or self._dialog is not None:
            return

        def dismiss(_event: ft.Event | None = None) -> None:
            if self._dialog is dialog:
                self._dialog = None

        def cancel(_event: ft.Event) -> None:
            if self._dialog is dialog:
                dismiss()
                self._page.pop_dialog()

        async def save(_event: ft.Event) -> None:
            if self.busy or self._dialog is not dialog:
                return
            dismiss()
            self._page.pop_dialog()
            self.success.show()
            self._start("Guardando operación…")
            try:
                try:
                    await action()
                except ApiError as error:
                    uncertain = isinstance(error, (ApiConnectionError, ApiTimeoutError, ApiResponseError)) or (
                        isinstance(error, ApiHttpError) and error.status >= 500
                    )
                    if uncertain:
                        invalidate()
                    await self._show_error(error, retry=retry if uncertain else None, fields=fields, uncertain=uncertain)
                    return
                self.success.show(success)
                invalidate()
                self.status.show("Actualizando datos…", busy=True)
                self._page.update()
                try:
                    await refresh()
                except ApiError as error:
                    await self._show_error(error, retry=retry)
                else:
                    self.status.show()
            finally:
                self._finish()

        dialog = confirmation_dialog(title, message, cancel, save, dismiss)
        self._dialog = dialog
        self._page.show_dialog(dialog)

    def _start(self, message: str) -> None:
        self.busy = self.body.disabled = True
        self._set_retry(None)
        self.status.show(message, busy=True)
        self._page.update()

    def _finish(self) -> None:
        self.busy = self.body.disabled = False
        self._page.update()

    async def _show_error(
        self, error: ApiError, *, retry: Callable[[], Awaitable[None]] | None,
        fields: Mapping[str, ErrorControl] | None = None, uncertain: bool = False,
    ) -> None:
        if await self._handle_session_error(error):
            return
        message = session_error_message(error)
        if isinstance(error, ApiHttpError) and error.status == 409:
            message = error.message
        if isinstance(error, ApiHttpError) and error.status == 422:
            errors = {
                name: values[0] for name, values in error.errors.items()
                if isinstance(values, list) and values and isinstance(values[0], str)
            }
            if fields is not None:
                show_field_errors(fields, errors)
            message = " ".join(text for name, text in errors.items() if fields is None or name not in fields) or message
        if uncertain:
            message = f"{message} No se pudo confirmar la escritura. Consulta los datos antes de volver a intentarlo."
        self.status.show(message, error=True)
        self._set_retry(retry)
