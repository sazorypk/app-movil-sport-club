"""Temas claro/oscuro y paleta de colores consistente de la aplicación."""

import flet as ft

COLOR_SEMILLA = ft.Colors.INDIGO

# Estados generales de la aplicación.
EXITO = ft.Colors.GREEN_600
ERROR = ft.Colors.RED_600
ALERTA = ft.Colors.AMBER_700
INFO = ft.Colors.BLUE_600

# Estados propios del dominio (membresías y pagos).
ESTADOS = {
    "active": ("Activa", ft.Colors.GREEN_600, ft.Icons.CHECK_CIRCLE),
    "pending": ("Pendiente", ft.Colors.AMBER_700, ft.Icons.HOURGLASS_TOP),
    "cancelled": ("Cancelada", ft.Colors.BLUE_GREY_500, ft.Icons.CANCEL),
    "por_vencer": ("Por vencer", ft.Colors.ORANGE_700, ft.Icons.NOTIFICATIONS_ACTIVE),
    "vencida": ("Vencida", ft.Colors.RED_600, ft.Icons.EVENT_BUSY),
    "pago_pendiente": ("Pago pendiente", ft.Colors.AMBER_700, ft.Icons.PAYMENTS),
    "activada": ("Activada", ft.Colors.GREEN_600, ft.Icons.VERIFIED),
    "cancelada": ("Cancelada", ft.Colors.BLUE_GREY_500, ft.Icons.CANCEL),
    "paid": ("Pagado", ft.Colors.GREEN_600, ft.Icons.PAID),
    "voided": ("Anulado", ft.Colors.RED_600, ft.Icons.MONEY_OFF),
}

# Colores para series de los gráficos (uno por plan o por serie).
COLORES_SERIES = [
    ft.Colors.INDIGO_400,
    ft.Colors.TEAL_400,
    ft.Colors.ORANGE_400,
    ft.Colors.PINK_400,
    ft.Colors.LIGHT_BLUE_400,
    ft.Colors.LIME_600,
    ft.Colors.PURPLE_300,
    ft.Colors.BROWN_400,
]


def estado(clave: str) -> tuple[str, str, ft.IconData]:
    return ESTADOS.get(clave, (clave.capitalize(), ft.Colors.GREY_600, ft.Icons.HELP_OUTLINE))


def tema_claro() -> ft.Theme:
    return ft.Theme(color_scheme_seed=COLOR_SEMILLA, use_material3=True)


def tema_oscuro() -> ft.Theme:
    return ft.Theme(color_scheme_seed=COLOR_SEMILLA, use_material3=True)


def aplicar_temas(page: ft.Page, modo: str = "light") -> None:
    page.theme = tema_claro()
    page.dark_theme = tema_oscuro()
    page.theme_mode = ft.ThemeMode.DARK if modo == "dark" else ft.ThemeMode.LIGHT
