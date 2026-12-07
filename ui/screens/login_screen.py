"""Pantalla de inicio de sesión contra POST /api/v1/login."""

from __future__ import annotations

from typing import TYPE_CHECKING

import flet as ft

import config
import validators
from services.api_client import ApiError, SinConexionError, ValidacionError
from ui import theme

if TYPE_CHECKING:
    from main import SportClubApp


class LoginScreen(ft.Container):
    def __init__(self, app: "SportClubApp", mensaje: str | None = None):
        super().__init__(expand=True, padding=24, alignment=ft.Alignment.CENTER)
        self.app = app
        self.email = ft.TextField(
            label="Correo electrónico",
            prefix_icon=ft.Icons.EMAIL,
            keyboard_type=ft.KeyboardType.EMAIL,
            autofocus=True,
            max_length=255,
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
        self.boton = ft.FilledButton("Ingresar", icon=ft.Icons.LOGIN, on_click=self._ingresar, expand=True)
        self.content = ft.Column(
            [
                ft.Icon(ft.Icons.SPORTS_SOCCER, size=72, color=ft.Colors.PRIMARY),
                ft.Text(config.APP_NAME, size=28, weight=ft.FontWeight.BOLD),
                ft.Text("Inicia sesión con tu cuenta del club", color=ft.Colors.ON_SURFACE_VARIANT),
                ft.Container(height=10),
                self.email,
                self.password,
                self.aviso,
                ft.Row([self.boton, self.progreso]),
            ],
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            width=380,
            tight=True,
            spacing=12,
            scroll=ft.ScrollMode.AUTO,
        )

    def _mostrar_aviso(self, texto: str, color=theme.ERROR):
        self.aviso.value = texto
        self.aviso.color = color
        self.aviso.visible = True

    async def _ingresar(self, e):
        self.email.error_text = validators.validar_email(self.email.value)
        self.password.error_text = validators.requerido(self.password.value, "contraseña")
        self.aviso.visible = False
        if self.email.error_text or self.password.error_text:
            self.update()
            return

        self.boton.disabled = True
        self.progreso.visible = True
        self.update()
        try:
            usuario = await self.app.auth.login(self.email.value, self.password.value)
        except ValidacionError as exc:
            errores = exc.errores_por_campo()
            self.email.error_text = errores.get("email")
            self.password.error_text = errores.get("password")
            if not errores:
                self._mostrar_aviso(exc.mensaje)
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
