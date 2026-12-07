"""Punto de entrada de la aplicación móvil Sport Club (Flet).

Arquitectura MVC adaptada a Flet:
- Modelo: models.py (clases de datos) y services/ (acceso a la API).
- Vista: ui/screens/ y ui/components.py.
- Controlador: la clase SportClubApp de este archivo, que maneja la sesión, la
  navegación entre pantallas y el tema, y entrega los servicios a las vistas.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

import flet as ft

import config
from models import User
from services import alertas_service
from services.api_client import ApiClient, ApiError, SinConexionError
from services.auth_service import AuthService
from services.clima_service import ClimaService
from services.dashboard_service import DashboardService
from services.membresias_service import MembresiasService
from services.pagos_service import PagosService
from services.planes_service import PlanesService
from services.sedes_service import SedesService
from ui import theme
from ui.components import DialogoConfirmacion, VistaCargando, VistaError, mostrar_mensaje
from ui.screens.alertas_screen import AlertasScreen
from ui.screens.base import PantallaBase
from ui.screens.clima_screen import ClimaScreen
from ui.screens.dashboard_screen import DashboardScreen
from ui.screens.historial_screen import HistorialScreen
from ui.screens.login_screen import LoginScreen
from ui.screens.membresias_screen import MembresiasScreen
from ui.screens.pagos_screen import PagosScreen
from ui.screens.planes_screen import PlanesScreen

# (clave, texto, ícono, pantalla, solo_master)
MENU = [
    ("dashboard", "Dashboard", ft.Icons.DASHBOARD, DashboardScreen, False),
    ("membresias", "Membresías", ft.Icons.CARD_MEMBERSHIP, MembresiasScreen, False),
    ("planes", "Planes", ft.Icons.CATEGORY, PlanesScreen, False),
    ("historial", "Historial", ft.Icons.TABLE_CHART, HistorialScreen, False),
    ("pagos", "Pagos", ft.Icons.PAYMENTS, PagosScreen, True),
    ("alertas", "Alertas", ft.Icons.NOTIFICATIONS, AlertasScreen, False),
    ("clima", "Clima de sedes", ft.Icons.WB_SUNNY, ClimaScreen, False),
]


class SportClubApp:
    def __init__(self, page: ft.Page):
        self.page = page
        self.storage = ft.SharedPreferences()
        self.client = ApiClient()
        self.client.on_unauthorized = self._sesion_vencida

        # Un servicio por entidad, todos con el mismo cliente HTTP.
        self.auth = AuthService(self.client, self.storage)
        self.planes = PlanesService(self.client)
        self.sedes = SedesService(self.client)
        self.membresias = MembresiasService(self.client)
        self.pagos = PagosService(self.client)
        self.dashboard = DashboardService(self.client)
        self.clima = ClimaService(self.client)

        self.usuario: Optional[User] = None
        self.menu: list = []
        self.actual: Optional[str] = None
        self.contenido = ft.Container(expand=True)

    # ------------------------------------------------------------------ inicio
    async def arrancar(self):
        page = self.page
        page.title = config.APP_NAME
        page.padding = 0
        if not page.web and page.platform == ft.PagePlatform.WINDOWS:
            # Ícono de la ventana en escritorio (en web se usa assets/favicon.png).
            page.window.icon = str(Path(__file__).parent / "assets" / "icon.ico")
        modo = await self.storage.get(config.STORAGE_THEME_KEY)
        theme.aplicar_temas(page, str(modo or "light"))
        page.add(ft.SafeArea(self.contenido, expand=True))
        await self.restaurar_sesion()

    async def restaurar_sesion(self, e=None):
        """La sesión se mantiene al reabrir la app mientras el token sea válido."""
        self._mostrar(VistaCargando("Verificando sesión..."))
        try:
            usuario = await self.auth.restaurar_sesion()
        except SinConexionError as exc:
            self._mostrar(VistaError(exc.mensaje, self.restaurar_sesion, sin_conexion=True))
            return
        except ApiError as exc:
            self._mostrar(VistaError(exc.mensaje, self.restaurar_sesion))
            return
        if usuario:
            await self.iniciar(usuario)
        else:
            self.mostrar_login()

    def _mostrar(self, control: ft.Control):
        self.contenido.content = control
        self.page.update()

    # ----------------------------------------------------------------- sesión
    def mostrar_login(self, mensaje: Optional[str] = None):
        self.usuario = None
        self.page.appbar = None
        self.page.drawer = None
        self._mostrar(LoginScreen(self, mensaje))

    async def iniciar(self, usuario: User):
        self.usuario = usuario
        # Las opciones del menú dependen del rol del usuario.
        self.menu = [item for item in MENU if not item[4] or usuario.es_master]
        self.page.drawer = self._crear_drawer()
        # Barra negra con el logo blanco, igual a la barra de la web.
        self.page.appbar = ft.AppBar(
            title=self._titulo_barra(config.APP_NAME),
            leading=ft.IconButton(ft.Icons.MENU, tooltip="Menú", on_click=self._abrir_menu),
            bgcolor=theme.NEGRO,
            color=ft.Colors.WHITE,
            actions=[
                ft.IconButton(self._icono_tema(), tooltip="Cambiar tema claro/oscuro", on_click=self._cambiar_tema),
                ft.IconButton(ft.Icons.LOGOUT, tooltip="Cerrar sesión", on_click=self._confirmar_logout),
            ],
        )
        await self.navegar("dashboard")
        await self._avisar_alertas()

    async def _avisar_alertas(self):
        """Notificación visual cuando se cumple la regla de negocio."""
        try:
            membresias = await self.membresias.listar_todas(max_paginas=2)
        except ApiError:
            return
        alertas = alertas_service.alertas_activas(membresias)
        if alertas:
            mostrar_mensaje(self.page, f"Tienes {len(alertas)} alerta(s) de membresías. Revisa la sección Alertas.",
                            "alerta")

    async def _sesion_vencida(self):
        """401: el token no es válido o venció; se vuelve al inicio de sesión."""
        await self.auth.limpiar_sesion()
        self.mostrar_login("Tu sesión venció o no es válida. Inicia sesión de nuevo.")

    def _confirmar_logout(self, e):
        self.page.show_dialog(DialogoConfirmacion(
            "Cerrar sesión", "¿Deseas cerrar tu sesión? El token se revocará en el servidor.",
            self._logout, texto_confirmar="Cerrar sesión",
        ))

    async def _logout(self):
        await self.auth.logout()
        self.mostrar_login("Sesión cerrada correctamente.")

    # ------------------------------------------------------------- navegación
    def _crear_drawer(self) -> ft.NavigationDrawer:
        return ft.NavigationDrawer(
            controls=[
                ft.Container(
                    content=ft.Column([
                        ft.Image(src=theme.LOGO_BLANCO, height=56, fit=ft.BoxFit.CONTAIN,
                                 semantics_label="Logo de Sport Club"),
                        ft.Container(height=6),
                        ft.Text(self.usuario.name, weight=ft.FontWeight.BOLD, color=ft.Colors.WHITE),
                        ft.Text(f"{self.usuario.email} · {self.usuario.rol_legible}", size=12,
                                color=ft.Colors.with_opacity(0.7, ft.Colors.WHITE)),
                    ], spacing=2),
                    bgcolor=theme.NEGRO,
                    padding=ft.Padding.only(left=24, top=24, right=24, bottom=16),
                    margin=ft.Margin.only(bottom=8),
                ),
                *[ft.NavigationDrawerDestination(label=texto, icon=icono) for _, texto, icono, _, _ in self.menu],
                ft.Divider(),
                ft.NavigationDrawerDestination(label="Cerrar sesión", icon=ft.Icons.LOGOUT),
            ],
            on_change=self._menu_cambiado,
        )

    @staticmethod
    def _titulo_barra(texto: str) -> ft.Control:
        return ft.Row(
            [
                ft.Image(src=theme.LOGO_BLANCO, height=34, fit=ft.BoxFit.CONTAIN, semantics_label="Sport Club"),
                ft.Text(texto, color=ft.Colors.WHITE, weight=ft.FontWeight.W_600, size=18),
            ],
            spacing=10,
            tight=True,
        )

    async def _abrir_menu(self, e):
        await self.page.show_drawer()

    async def _menu_cambiado(self, e):
        indice = self.page.drawer.selected_index
        await self.page.close_drawer()
        if indice >= len(self.menu):
            self._confirmar_logout(e)
            return
        await self.navegar(self.menu[indice][0])

    async def navegar(self, clave: str, *args):
        pantallas = {item[0]: item for item in self.menu}
        if clave not in pantallas:
            clave = "dashboard"
        _, texto, _, clase, _ = pantallas[clave]
        self.actual = clave
        if self.page.drawer:
            self.page.drawer.selected_index = [item[0] for item in self.menu].index(clave)
        if self.page.appbar:
            self.page.appbar.title = self._titulo_barra(texto)
        pantalla: PantallaBase = clase(self, *args)
        self._mostrar(pantalla)
        await pantalla.cargar()

    # ------------------------------------------------------------------- tema
    def _icono_tema(self):
        return ft.Icons.LIGHT_MODE if self.page.theme_mode == ft.ThemeMode.DARK else ft.Icons.DARK_MODE

    async def _cambiar_tema(self, e):
        oscuro = self.page.theme_mode != ft.ThemeMode.DARK
        self.page.theme_mode = ft.ThemeMode.DARK if oscuro else ft.ThemeMode.LIGHT
        e.control.icon = self._icono_tema()
        await self.storage.set(config.STORAGE_THEME_KEY, "dark" if oscuro else "light")
        self.page.update()


async def main(page: ft.Page):
    app = SportClubApp(page)
    await app.arrancar()


if __name__ == "__main__":
    ft.run(main, assets_dir="assets")
