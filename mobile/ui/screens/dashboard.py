"""Información de sesión y navegación hacia las secciones del proyecto."""

from collections.abc import Awaitable, Callable
from datetime import datetime

import flet as ft

from models import User
from ui.components import StatusMessage
from ui.screens.categorias import CategoriasScreen
from ui.screens.historial import HistorialScreen
from ui.screens.inventario import InventarioScreen
from ui.screens.productos import ProductosScreen
from ui.screens.resumen import ResumenScreen
from ui.styles import CONTENT_WIDTH, chip, icon_tile, section_title, surface

SECTIONS = (
    ("Dashboard", ft.Icons.DASHBOARD_OUTLINED),
    ("Productos", ft.Icons.INVENTORY_2_OUTLINED),
    ("Categorías", ft.Icons.CATEGORY_OUTLINED),
    ("Inventario", ft.Icons.WAREHOUSE_OUTLINED),
    ("Historial", ft.Icons.HISTORY),
)


def section_permissions(user: User) -> tuple[str, ...]:
    """Permisos de las operaciones futuras según las policies de Laravel."""
    if user.role == "administrador":
        return (
            "",
            "Puedes consultar, crear, editar y eliminar productos.",
            "Puedes consultar, crear, editar y eliminar categorías.",
            "Puedes consultar y actualizar existencias y registrar movimientos.",
            "Puedes consultar, editar y eliminar movimientos.",
        )
    return (
        "",
        "Puedes consultar productos.",
        "Puedes consultar categorías.",
        "Puedes consultar y actualizar existencias y registrar movimientos.",
        "Puedes consultar movimientos.",
    )


class DashboardScreen:
    def __init__(
        self, page: ft.Page, user: User, logout: Callable[[], Awaitable[None]],
        *, productos: ProductosScreen | None = None, categorias: CategoriasScreen | None = None,
        inventario: InventarioScreen | None = None, historial: HistorialScreen | None = None,
        resumen: ResumenScreen | None = None,
    ) -> None:
        self._page = page
        self._user = user
        self._logout = logout
        self._productos = productos
        self._categorias = categorias
        self._inventario = inventario
        self._screens = {0: resumen, 1: productos, 2: categorias, 3: inventario, 4: historial}
        self._selected = 0
        self.menu = ft.IconButton(ft.Icons.MENU, tooltip="Abrir menú", on_click=self.open_menu)
        self.theme_button = ft.IconButton(on_click=self.toggle_theme)
        self._show_theme_action()
        self.status = StatusMessage()
        self.connection = ft.Text(visible=False)
        self.retry = ft.TextButton("Reintentar cierre de sesión", visible=False, on_click=self.retry_logout)
        self.content = ft.Column(horizontal_alignment=ft.CrossAxisAlignment.STRETCH)
        self.drawer = ft.NavigationDrawer(
            on_change=self.select,
            controls=[
                ft.Container(
                    ft.Column([section_title("Tienda de Mascotas", ft.Icons.PETS),
                               ft.Text(user.role.capitalize(), color=ft.Colors.ON_SURFACE_VARIANT)]),
                    padding=20,
                ),
                *[ft.NavigationDrawerDestination(label=label, icon=icon) for label, icon in SECTIONS],
                ft.NavigationDrawerDestination(label="Cerrar sesión", icon=ft.Icons.LOGOUT),
            ],
        )
        self.control = ft.Container(
            ft.Column([
                surface(ft.Row([
                    self.menu, icon_tile(ft.Icons.PETS, size=42, color=ft.Colors.ON_PRIMARY_FIXED,
                                         bgcolor=ft.Colors.PRIMARY_FIXED),
                    ft.Column([
                        ft.Text("Tienda de Mascotas", size=19, weight=ft.FontWeight.W_700),
                        ft.Text("Gestión de inventario", size=12, color=ft.Colors.ON_SURFACE_VARIANT),
                    ], expand=True, spacing=1),
                    self.theme_button,
                ], spacing=8), padding=6),
                self.connection, self.content, self.status.control, self.retry,
            ], spacing=16, horizontal_alignment=ft.CrossAxisAlignment.STRETCH),
            width=CONTENT_WIDTH,
            padding=12,
        )
        self._show_section(0)

    async def load_initial(self) -> None:
        if self._screens[0] is not None:
            await self._screens[0].load()

    def show_connection(self, online: bool | None, last_sync: str | None, storage_ok: bool) -> None:
        state = {True: "En línea", False: "Sin conexión", None: "Comprobando conexión"}[online]
        timestamp = datetime.fromisoformat(last_sync).astimezone().strftime("%d/%m/%Y %H:%M:%S") if last_sync else "Sin sincronizar"
        copy_status = "" if storage_ok else " · Copia local no disponible"
        value = f"{state} · Última sincronización: {timestamp}{copy_status}"
        if self.connection.value != value:
            self.connection.visible = True
            self.connection.value = value
            self._page.update()

    async def refresh_current(self) -> None:
        screen = self._screens[self._selected]
        if screen is not None and not screen.busy:
            await screen.load()

    def toggle_theme(self, _event: ft.Event) -> None:
        dark = self._page.theme_mode == ft.ThemeMode.DARK
        self._page.theme_mode = ft.ThemeMode.LIGHT if dark else ft.ThemeMode.DARK
        self._show_theme_action()
        self._page.update()

    def _show_theme_action(self) -> None:
        dark = getattr(self._page, "theme_mode", None) == ft.ThemeMode.DARK
        self.theme_button.icon = ft.Icons.LIGHT_MODE_OUTLINED if dark else ft.Icons.DARK_MODE_OUTLINED
        self.theme_button.tooltip = "Activar tema claro" if dark else "Activar tema oscuro"

    async def open_menu(self, _event: ft.Event) -> None:
        if self._catalog_busy():
            return
        await self._page.show_drawer()

    async def select(self, event: ft.Event[ft.NavigationDrawer]) -> None:
        index = event.control.selected_index
        if self.menu.disabled or not 0 <= index <= len(SECTIONS):
            return
        if self._catalog_busy():
            return
        await self._page.close_drawer()
        if index == len(SECTIONS):
            self.drawer.selected_index = self._selected
            await self._logout()
            return

        self._show_section(index)
        self._page.update()
        screen = self._screens.get(index)
        if screen is not None:
            await screen.load()

    async def open_category_products(self, category_id: int) -> None:
        if self._productos is None or self._catalog_busy():
            return
        self._show_section(1)
        self._page.update()
        await self._productos.load(categoria_id=category_id)

    async def open_product_inventory(self, product_id: int) -> None:
        if self._inventario is None or self._catalog_busy():
            return
        self._show_section(3)
        self._page.update()
        await self._inventario.load(product_id=product_id)

    def _catalog_busy(self) -> bool:
        return any(screen is not None and screen.busy for screen in self._screens.values())

    async def retry_logout(self, _event: ft.Event) -> None:
        await self._logout()

    def show_logout_status(
        self, message: str, *, busy: bool = False, error: bool = False, retry: bool = False
    ) -> None:
        self.menu.disabled = busy
        self.retry.visible = retry
        self.status.show(message, busy=busy, error=error)
        self._page.update()

    def _show_section(self, index: int) -> None:
        self._selected = index
        self.drawer.selected_index = index
        screen = self._screens.get(index)
        if screen is not None and index != 0:
            self.content.controls = [screen.control]
            return
        title = section_title(*SECTIONS[index], large=True)
        if index == 0:
            self.content.controls = [self._welcome()]
            if screen is not None:
                screen.prepare()
                self.content.controls.append(screen.control)
        else:
            self.content.controls = [
                title, ft.Text("Pendiente de implementación."),
                ft.Text(section_permissions(self._user)[index]),
            ]

    def _welcome(self) -> ft.Container:
        role = self._user.role.capitalize()
        mint = ft.Colors.ON_PRIMARY_FIXED_VARIANT
        return ft.Container(
            ft.Stack([
                ft.Container(
                    ft.Icon(ft.Icons.PETS, size=105, color=ft.Colors.with_opacity(0.15, mint)),
                    right=16, bottom=-22,
                ),
                ft.Container(
                    ft.Icon(ft.Icons.PETS, size=56, color=ft.Colors.with_opacity(0.12, mint)),
                    right=120, top=8,
                ),
                ft.Row([
                    icon_tile(ft.Icons.PERSON_OUTLINE, size=54, color=mint,
                              bgcolor=ft.Colors.with_opacity(0.14, mint)),
                    ft.Container(width=1, height=54, bgcolor=ft.Colors.with_opacity(0.4, mint)),
                    ft.Column([
                        ft.Text(f"¡Bienvenido, {role.lower()}!", size=22, weight=ft.FontWeight.W_700,
                                color=ft.Colors.ON_PRIMARY_FIXED),
                        ft.Text(self._user.name, color=mint, size=14),
                        ft.Row([
                            chip(f"Rol: {role}", ft.Icons.PERSON_OUTLINE),
                            ft.Text(self._user.email, color=mint, size=12),
                        ], wrap=True, spacing=8, run_spacing=5),
                    ], expand=True, spacing=4),
                ], spacing=11),
            ]),
            gradient=ft.LinearGradient(
                begin=ft.Alignment.CENTER_LEFT, end=ft.Alignment.CENTER_RIGHT,
                colors=[ft.Colors.PRIMARY_FIXED, ft.Colors.PRIMARY_FIXED_DIM],
            ),
            clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
            border=ft.Border.all(1, ft.Colors.with_opacity(0.28, mint)), border_radius=20, padding=14,
        )
