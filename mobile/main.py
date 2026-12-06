import asyncio

import flet as ft
from flet_secure_storage import SecureStorage

from models import User
from services.api_client import ApiClient, ApiError, ApiHttpError
from services.auth_service import AuthService, SessionStorageError
from services.categorias_service import CategoriasService
from services.movimientos_service import MovimientosService
from services.productos_service import ProductosService
from services.recursos_mascotas_service import RecursosMascotasService
from services.resumen_service import ResumenService
from ui.components import StatusMessage, session_error_message
from ui.screens.categorias import CategoriasScreen
from ui.screens.dashboard import DashboardScreen
from ui.screens.historial import HistorialScreen
from ui.screens.inventario import InventarioScreen
from ui.screens.login import LoginScreen
from ui.screens.productos import ProductosScreen
from ui.screens.resumen import ResumenScreen
from ui.styles import app_theme, section_title, surface


class SessionNavigation:
    def __init__(self, page: ft.Page, auth: AuthService, api: ApiClient | None = None) -> None:
        self.page = page
        self.auth = auth
        self.api = api
        self.user: User | None = None
        self.dashboard: DashboardScreen | None = None
        self.login_screen: LoginScreen | None = None
        self._busy = False

    async def restore(self, _event: ft.Event | None = None) -> None:
        if self._busy:
            return
        self._busy = True
        status = StatusMessage()
        status.show("Comprobando sesión…", busy=True)
        retry = ft.Button("Reintentar", on_click=self.restore, visible=False)
        self._render(surface(
            ft.Column([section_title("Tienda de Mascotas", ft.Icons.PETS), status.control, retry], spacing=16),
            width=454, padding=24, margin=ft.Margin.symmetric(horizontal=8, vertical=28),
        ))
        try:
            user = await self.auth.restore_session()
            if user is None:
                self._show_login()
            else:
                self._show_dashboard(user)
                await self.dashboard.load_initial()
        except (ApiError, SessionStorageError) as error:
            if not await self.handle_authenticated_error(error):
                status.show(session_error_message(error), error=True)
                retry.visible = True
                self.page.update()
        finally:
            self._busy = False

    async def login(self, email: str, password: str) -> None:
        user = await self.auth.login(email, password)
        self._show_dashboard(user)
        await self.dashboard.load_initial()

    async def logout(self) -> None:
        dashboard = self.dashboard
        if self._busy or dashboard is None:
            return
        self._busy = True
        dashboard.show_logout_status("Cerrando sesión…", busy=True)
        try:
            await self.auth.logout()
        except ApiError as error:
            if not await self.handle_authenticated_error(error):
                forbidden = isinstance(error, ApiHttpError) and error.status == 403
                dashboard.show_logout_status(
                    f"No se pudo confirmar la revocación. {session_error_message(error)}",
                    error=True,
                    retry=not forbidden,
                )
        else:
            await self._clear_session("Sesión cerrada.")
        finally:
            self._busy = False

    async def handle_authenticated_error(self, error: Exception) -> bool:
        if isinstance(error, ApiHttpError) and error.status == 401:
            await self._clear_session("Tu sesión ha vencido o no es válida. Inicia sesión de nuevo.")
            return True
        return False

    async def _clear_session(self, message: str) -> None:
        self.user = None
        self.dashboard = None
        try:
            await self.auth.clear_session()
        except SessionStorageError:
            self._show_login(f"{message} No se pudo limpiar el almacenamiento seguro.", cleanup=True)
        else:
            self._show_login(message)

    async def _retry_cleanup(self, _event: ft.Event) -> None:
        if self._busy:
            return
        self._busy = True
        try:
            await self._clear_session("Inicia sesión para continuar.")
        finally:
            self._busy = False

    def _show_login(self, message: str = "", *, cleanup: bool = False) -> None:
        self.login_screen = LoginScreen(
            self.login, self.page.update, message, self._retry_cleanup if cleanup else None
        )
        self._render(self.login_screen.control)

    def _show_dashboard(self, user: User) -> None:
        self.user = user
        self.login_screen = None
        productos = None
        categorias = None
        inventario = None
        historial = None
        resumen = None
        if self.api is not None:
            productos_service = ProductosService(self.api)
            categorias_service = CategoriasService(self.api)
            movimientos_service = MovimientosService(self.api)
            gestionar = user.role == "administrador"
            resumen = ResumenScreen(
                self.page, ResumenService(self.api, movimientos_service), RecursosMascotasService(self.api),
                self.handle_authenticated_error,
            )
            productos = ProductosScreen(
                self.page, productos_service, categorias_service, gestionar,
                self.handle_authenticated_error, open_inventory=self._open_product_inventory,
            )
            categorias = CategoriasScreen(
                self.page, categorias_service, productos_service, gestionar,
                self.handle_authenticated_error, self._open_category_products,
            )

            def inventory_changed() -> None:
                productos.invalidate_stock()
                historial.invalidate_history()

            def history_changed() -> None:
                productos.invalidate_stock()
                inventario.invalidate_stock()

            inventario = InventarioScreen(
                self.page, productos_service, movimientos_service,
                self.handle_authenticated_error, inventory_changed,
            )
            historial = HistorialScreen(
                self.page, productos_service, movimientos_service, gestionar,
                self.handle_authenticated_error, history_changed,
            )
        self.dashboard = DashboardScreen(
            self.page, user, self.logout, productos=productos, categorias=categorias,
            inventario=inventario, historial=historial, resumen=resumen,
        )
        self._render(self.dashboard.control, self.dashboard.drawer)

    async def _open_category_products(self, category_id: int) -> None:
        if self.dashboard is not None:
            await self.dashboard.open_category_products(category_id)

    async def _open_product_inventory(self, product_id: int) -> None:
        if self.dashboard is not None:
            await self.dashboard.open_product_inventory(product_id)

    def _render(self, control: ft.Control, drawer: ft.NavigationDrawer | None = None) -> None:
        self.page.drawer = drawer
        self.page.controls[:] = [ft.SafeArea(content=control)]
        self.page.update()


async def main(page: ft.Page) -> None:
    page.title = "Tienda de Mascotas"
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER
    page.scroll = ft.ScrollMode.AUTO
    page.theme = app_theme()
    page.dark_theme = app_theme(dark=True)
    page.theme_mode = ft.ThemeMode.LIGHT
    storage = SecureStorage()
    client = await asyncio.to_thread(ApiClient)
    await SessionNavigation(page, AuthService(client, storage), client).restore()


if __name__ == "__main__":
    ft.run(main)
