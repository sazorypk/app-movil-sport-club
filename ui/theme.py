"""Temas claro/oscuro y paleta de colores de la aplicación.

Usa los mismos colores de la web (public/css/app-ui.css y landing.css): negro #111 en la
barra superior, el rojo de Sport Club como color principal y los mismos tonos de estado.
"""

import flet as ft

# Colores de la marca (iguales a la web).
ROJO_MARCA = "#e50914"
ROJO = "#c8101a"  # botones y acentos (mejor contraste con texto blanco)
ROJO_OSCURO = "#9f0c13"
NEGRO = "#111111"
FONDO_CLARO = "#f4f5f7"
FONDO_OSCURO = "#0b0b0c"
SUPERFICIE_OSCURA = "#18191b"
BORDE_CLARO = "#e4e6ea"
BORDE_OSCURO = "#2c2e33"

# Tonos de estado (los mismos de la web y de los chips).
EXITO = "#2e9d55"
ERROR = ROJO_MARCA
ALERTA = "#e0a100"
INFO = "#3b6fd4"
INDIGO = "#5c6bc0"
TEAL = "#26a69a"
SECUNDARIO = "#6c757d"

# Logo con la S y "SPORT" en blanco, para la barra negra y los fondos oscuros.
LOGO_BLANCO = "logo-blanco.png"

# Estados propios del dominio (membresías y pagos).
ESTADOS = {
    "active": ("Activa", EXITO, ft.Icons.CHECK_CIRCLE),
    "pending": ("Pendiente", ALERTA, ft.Icons.HOURGLASS_TOP),
    "cancelled": ("Cancelada", SECUNDARIO, ft.Icons.CANCEL),
    "por_vencer": ("Por vencer", ALERTA, ft.Icons.NOTIFICATIONS_ACTIVE),
    "vencida": ("Vencida", ERROR, ft.Icons.EVENT_BUSY),
    "pago_pendiente": ("Pago pendiente", ALERTA, ft.Icons.PAYMENTS),
    "activada": ("Activada", EXITO, ft.Icons.VERIFIED),
    "cancelada": ("Cancelada", SECUNDARIO, ft.Icons.CANCEL),
    "paid": ("Pagado", EXITO, ft.Icons.PAID),
    "voided": ("Anulado", ERROR, ft.Icons.MONEY_OFF),
}

# Colores de las series de los gráficos (los mismos de la web).
COLORES_SERIES = [INFO, TEAL, "#ffa726", ROJO_MARCA, INDIGO, "#8d6e63", "#ab47bc", "#7cb342"]


def estado(clave: str) -> tuple[str, str, ft.IconData]:
    return ESTADOS.get(clave, (clave.capitalize(), SECUNDARIO, ft.Icons.HELP_OUTLINE))


def _tema(oscuro: bool) -> ft.Theme:
    superficie = SUPERFICIE_OSCURA if oscuro else ft.Colors.WHITE
    borde = BORDE_OSCURO if oscuro else BORDE_CLARO
    texto = "#eceef1" if oscuro else "#1d1f23"
    return ft.Theme(
        color_scheme_seed=ROJO,
        use_material3=True,
        color_scheme=ft.ColorScheme(
            primary=ROJO_MARCA if oscuro else ROJO,
            on_primary=ft.Colors.WHITE,
            primary_container="#3a0d10" if oscuro else "#fde8e9",
            on_primary_container="#ffd9db" if oscuro else ROJO_OSCURO,
            surface=superficie,
            on_surface=texto,
            on_surface_variant="#a3a8b1" if oscuro else "#5f6672",
            outline_variant=borde,
            surface_container_low=superficie,
            surface_container=superficie,
            surface_container_high="#202226" if oscuro else ft.Colors.WHITE,
            error=ROJO_MARCA,
        ),
        scaffold_bgcolor=FONDO_OSCURO if oscuro else FONDO_CLARO,
        appbar_theme=ft.AppBarTheme(bgcolor=NEGRO, color=ft.Colors.WHITE, elevation=0, center_title=False),
        card_theme=ft.CardTheme(
            color=superficie,
            elevation=0,
            shape=ft.RoundedRectangleBorder(radius=14, side=ft.BorderSide(1, borde)),
        ),
        navigation_drawer_theme=ft.NavigationDrawerTheme(
            bgcolor=superficie,
            indicator_color=ft.Colors.with_opacity(0.14, ROJO_MARCA),
        ),
        divider_color=borde,
    )


def tema_claro() -> ft.Theme:
    return _tema(oscuro=False)


def tema_oscuro() -> ft.Theme:
    return _tema(oscuro=True)


def aplicar_temas(page: ft.Page, modo: str = "light") -> None:
    page.theme = tema_claro()
    page.dark_theme = tema_oscuro()
    page.theme_mode = ft.ThemeMode.DARK if modo == "dark" else ft.ThemeMode.LIGHT
