"""Pantalla de inicio de sesión contra POST /api/v1/login."""

from __future__ import annotations

from typing import TYPE_CHECKING

import flet as ft

import config
import validators
from services.api_client import ApiError, SinConexionError, ValidacionError
from ui import theme
from ui.components import Tarjeta

if TYPE_CHECKING:
    from main import SportClubApp


class LoginScreen(ft.Container):
    def __init__(self, app: "SportClubApp", mensaje: str | None = None):
        super().__init__(expand=True, padding=24, alignment=ft.Alignment.CENTER)
        self.app = app
        # Igual que en la web, se ingresa con el nombre de usuario.
        self.usuario = ft.TextField(
            label="Nombre de usuario",
            prefix_icon=ft.Icons.PERSON,
            autofocus=True,
            error_max_lines=2,
        )
        self.password = ft.TextField(
            label="Contraseña",
            prefix_icon=ft.Icons.LOCK,
            password=True,
            can_reveal_password=True,
            on_submit=self._ingresar,
        )
        self.aviso = ft.Text(mensaje or "", color=theme.ALERTA, visible=bool(mensaje), text_align=ft.TextAlign.CENTER)
        self.progreso = ft.ProgressRing(width=22, height=22, visible=False)
        self.boton = ft.FilledButton(
            "Entrar", icon=ft.Icons.LOGIN, on_click=self._ingresar, expand=True,
            style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=10), padding=16),
        )
        # Mismo diseño que el inicio de sesión de la web: insignia negra con el logo blanco,
        # título, subtítulo y una tarjeta con el formulario.
        self.content = ft.Column(
            [
                ft.Container(
                    content=ft.Image(src=theme.LOGO_BLANCO, height=72, fit=ft.BoxFit.CONTAIN,
                                     semantics_label="Logo de Sport Club"),
                    bgcolor=theme.NEGRO,
                    border_radius=20,
                    padding=12,
                ),
                ft.Text("Iniciar sesión", size=26, weight=ft.FontWeight.BOLD),
                ft.Text("Entra con tu nombre de usuario para ver tu panel.", color=ft.Colors.ON_SURFACE_VARIANT,
                        text_align=ft.TextAlign.CENTER),
                ft.Container(height=4),
                Tarjeta(
                    ft.Column(
                        [self.usuario, self.password, self.aviso, ft.Row([self.boton, self.progreso])],
                        spacing=14,
                        tight=True,
                    ),
                    padding=20,
                ),
            ],
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            width=400,
            tight=True,
            spacing=10,
            scroll=ft.ScrollMode.AUTO,
        )

    def _mostrar_aviso(self, texto: str, color=theme.ERROR):
        self.aviso.value = texto
        self.aviso.color = color
        self.aviso.visible = True

    async def _ingresar(self, e):
        self.usuario.error = validators.validar_usuario(self.usuario.value)
        self.password.error = validators.requerido(self.password.value, "contraseña")
        self.aviso.visible = False
        if self.usuario.error or self.password.error:
            self.update()
            return

        self.boton.disabled = True
        self.progreso.visible = True
        self.update()
        try:
            usuario = await self.app.auth.login(self.usuario.value, self.password.value)
        except ValidacionError as exc:
            errores = exc.errores_por_campo()
            # La API reporta las credenciales incorrectas en "username" (o "email").
            # Se marca el campo y se muestra el mensaje completo arriba del botón.
            error_usuario = errores.get("username") or errores.get("email")
            self.usuario.error = error_usuario
            self.password.error = errores.get("password")
            if error_usuario and "password" not in errores:
                self.password.value = ""
            self._mostrar_aviso(error_usuario or errores.get("password") or exc.mensaje)
        except SinConexionError as exc:
            self._mostrar_aviso(exc.mensaje)
        except ApiError as exc:
            self._mostrar_aviso(exc.mensaje)
        else:
            await self.app.iniciar(usuario)
            return
        finally:
            self.boton.disabled = False
            self.progreso.visible = False
        self.update()
