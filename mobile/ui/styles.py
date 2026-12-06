"""Paleta, temas y superficies de la aplicación."""

from collections.abc import Awaitable, Callable

import flet as ft

CONTENT_WIDTH = 1200
type DialogHandler = Callable[[ft.Event], Awaitable[None] | None]


def app_theme(*, dark: bool = False) -> ft.Theme:
    primary, accent = ("#4ADE80", "#4ADE80") if dark else ("#166534", "#22C55E")
    background, surface = ("#101914", "#1C2922") if dark else ("#F4F7F5", "#FFFFFF")
    selection, text = ("#263B30", "#F1F5F9") if dark else ("#DCFCE7", "#1E293B")
    outline = "#385044" if dark else "#D7E4DC"
    shape = ft.RoundedRectangleBorder(radius=12)
    return ft.Theme(
        scaffold_bgcolor=background,
        color_scheme_seed=primary,
        color_scheme=ft.ColorScheme(
            primary=primary, on_primary="#102417" if dark else "#FFFFFF",
            primary_container=selection, on_primary_container=primary,
            primary_fixed="#133426" if dark else "#166534",
            primary_fixed_dim="#0C3F29" if dark else "#0A4A2A",
            on_primary_fixed="#F1F5F9" if dark else "#FFFFFF",
            on_primary_fixed_variant="#BFEBD0" if dark else "#DCFCE7",
            secondary=primary, secondary_container=selection,
            on_secondary_fixed="#53D5E9" if dark else "#0B665E",
            tertiary="#FBBF24" if dark else "#854D0E",
            on_tertiary_fixed="#FFAB64" if dark else "#9A3412",
            error="#FFB4AB" if dark else "#B42318",
            error_container="#492624" if dark else "#FEE4E2",
            surface=surface, surface_container_low=background,
            surface_container_high=selection, surface_container_highest=selection,
            on_surface=text, on_surface_variant="#BDCEC2" if dark else "#465C50",
            outline=accent, outline_variant=outline,
        ),
        input_decoration_theme=ft.InputDecorationTheme(
            filled=True, fill_color=background,
            border=ft.OutlineInputBorder(border_radius=12, side=ft.BorderSide(color=outline)),
        ),
        button_theme=ft.ButtonTheme(style=ft.ButtonStyle(shape=shape, elevation=0)),
        filled_button_theme=ft.FilledButtonTheme(style=ft.ButtonStyle(shape=shape)),
        dialog_theme=ft.DialogTheme(bgcolor=surface, shape=ft.RoundedRectangleBorder(radius=22)),
        navigation_drawer_theme=ft.NavigationDrawerTheme(bgcolor=surface, indicator_color=selection),
        data_table_theme=ft.DataTableTheme(
            heading_row_color=selection, divider_thickness=0.6, horizontal_margin=16,
            heading_text_style=ft.TextStyle(weight=ft.FontWeight.W_600),
        ),
    )


def surface(content: ft.Control, *, padding: int = 18, **layout) -> ft.Container:
    return ft.Container(
        content=content, padding=padding, bgcolor=ft.Colors.SURFACE, border_radius=20,
        border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
        shadow=ft.BoxShadow(
            blur_radius=14, offset=ft.Offset(0, 4), color=ft.Colors.with_opacity(0.07, ft.Colors.SHADOW),
        ),
        **layout,
    )


def chip(label: str, icon: ft.Icons) -> ft.Container:
    return ft.Container(
        ft.Row([
            ft.Icon(icon, size=15, color=ft.Colors.ON_PRIMARY_FIXED),
            ft.Text(label, size=12, color=ft.Colors.ON_PRIMARY_FIXED, weight=ft.FontWeight.W_600),
        ], spacing=6, tight=True),
        bgcolor=ft.Colors.with_opacity(0.12, ft.Colors.ON_PRIMARY_FIXED),
        border=ft.Border.all(1, ft.Colors.with_opacity(0.35, ft.Colors.ON_PRIMARY_FIXED_VARIANT)), border_radius=20,
        padding=ft.Padding.symmetric(horizontal=10, vertical=6),
    )


def form_fields(fields: list[ft.Control], *, wide: tuple[ft.Control, ...] = ()) -> ft.ResponsiveRow:
    for field in fields:
        field.col = 12 if any(field is item for item in wide) else {"xs": 12, "md": 6}
        if isinstance(field, ft.Dropdown):
            field.expand = True
    return ft.ResponsiveRow(fields, spacing=12, run_spacing=12)


def form_actions(*actions: ft.Control) -> ft.Row:
    return ft.Row(list(actions), spacing=8, wrap=True, run_spacing=8, alignment=ft.MainAxisAlignment.END)


def table_frame(table: ft.DataTable) -> ft.Row:
    return ft.Row([
        ft.Container(
            table, border_radius=12, clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
            border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
        ),
    ], scroll=ft.ScrollMode.ALWAYS, visible=False)


def confirmation_dialog(
    title: str, message: str, cancel: DialogHandler, confirm: DialogHandler, dismiss: DialogHandler,
) -> ft.AlertDialog:
    deleting = "eliminación" in title
    icon = ft.Icons.DELETE_OUTLINE if deleting else ft.Icons.CHECK_CIRCLE_OUTLINE
    color = ft.Colors.ERROR if deleting else ft.Colors.PRIMARY
    return ft.AlertDialog(
        modal=True, scrollable=True,
        icon=ft.Icon(icon, color=color, size=24),
        title=ft.Text(title, weight=ft.FontWeight.W_600),
        content=ft.Text(message, color=ft.Colors.ON_SURFACE_VARIANT),
        actions=[
            ft.TextButton("Cancelar", on_click=cancel),
            ft.FilledButton(
                "Confirmar", on_click=confirm,
                style=ft.ButtonStyle(bgcolor=ft.Colors.ERROR, color=ft.Colors.ON_ERROR) if deleting else None,
            ),
        ],
        on_dismiss=dismiss,
    )


def icon_tile(
    icon: ft.Icons, *, size: int = 42, color: ft.Colors = ft.Colors.PRIMARY,
    bgcolor: ft.Colors | str = ft.Colors.PRIMARY_CONTAINER,
) -> ft.Container:
    return ft.Container(
        ft.Icon(icon, size=size * 0.53, color=color), width=size, height=size,
        alignment=ft.Alignment.CENTER, border_radius=12, bgcolor=bgcolor,
    )


def section_title(title: str, icon: ft.Icons, *, large: bool = False) -> ft.Row:
    return ft.Row([
        icon_tile(icon, size=44 if large else 36),
        ft.Text(
            title, expand=True, weight=ft.FontWeight.W_600,
            theme_style=ft.TextThemeStyle.HEADLINE_SMALL if large else ft.TextThemeStyle.TITLE_MEDIUM,
        ),
    ], spacing=12)


def empty_text(message: str, icon: ft.Icons, *, visible: bool = True) -> ft.Row:
    return ft.Row([
        icon_tile(icon, size=34),
        ft.Text(message, color=ft.Colors.ON_SURFACE_VARIANT, expand=True),
    ], visible=visible, spacing=12)


def empty_panel(message: str, icon: ft.Icons) -> ft.Container:
    return ft.Container(
        ft.Column([
            ft.Icon(icon, color=ft.Colors.PRIMARY, size=34),
            ft.Text(message, color=ft.Colors.ON_SURFACE_VARIANT, text_align=ft.TextAlign.CENTER),
        ], spacing=10, horizontal_alignment=ft.CrossAxisAlignment.CENTER,
           alignment=ft.MainAxisAlignment.CENTER),
        bgcolor=ft.Colors.SURFACE_CONTAINER_LOW, border_radius=14, padding=14,
        height=112, alignment=ft.Alignment.CENTER,
    )
