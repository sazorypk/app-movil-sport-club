"""Pantalla de inicio de sesión contra POST /api/v1/login."""

from __future__ import annotations

from typing import TYPE_CHECKING

import flet as ft

import config
import validators
from services.api_client import ApiError, SinConexionError, ValidacionError
from ui import theme
from ui.components import Tarjeta, ancho_completo

if TYPE_CHECKING:
    from main import SportClubApp

# Medidas compartidas por los campos y el botón del formulario.
ALTO_CONTROL = 52
RADIO_CONTROL = 10


class LoginScreen(ft.Container):
    def __init__(self, app: "SportClubApp", mensaje: str | None = None):
        super().__init__(expand=True, padding=24, alignment=ft.Alignment.CENTER)
        self.app = app
        # Igual que en la web, se ingresa con el nombre de usuario. Campos y botón comparten
        # el mismo ancho (el de la tarjeta), la misma altura visual (ALTO_CONTROL) y el mismo
        # radio de esquinas (RADIO_CONTROL).
        self.usuario = ft.TextField(
            label="Nombre de usuario",
            prefix_icon=ft.Icons.PERSON,
            autofocus=True,
            error_max_lines=2,
            border_radius=RADIO_CONTROL,
        )
        self.password = ft.TextField(
            label="Contraseña",
            prefix_icon=ft.Icons.LOCK,
            password=True,
            can_reveal_password=True,
            on_submit=self._ingresar,
            error_max_lines=2,
            border_radius=RADIO_CONTROL,
        )
        self.aviso = ft.Text(mensaje or "", color=theme.ALERTA, visible=bool(mensaje), text_align=ft.TextAlign.CENTER)
        self.boton = ft.FilledButton(
            content=self._contenido_boton(cargando=False),
            on_click=self._ingresar,
            height=ALTO_CONTROL,
            style=ft.ButtonStyle(shape=ft.RoundedRectangleBorder(radius=RADIO_CONTROL)),
        )
        # Mismo diseño que el inicio de sesión de la web: insignia negra con el logo blanco,
        # título, subtítulo y una tarjeta con el formulario.
        self.content = ft.Column(
            [
                ft.Row(
                    [
                        ft.Container(
                            content=ft.Image(src=theme.LOGO_BLANCO, height=72, fit=ft.BoxFit.CONTAIN,
                                             semantics_label="Logo de Sport Club"),
                            bgcolor=theme.NEGRO,
                            border_radius=20,
                            padding=12,
                        ),
                    ],
                    alignment=ft.MainAxisAlignment.CENTER,
                ),
                ft.Text("Iniciar sesión", size=26, weight=ft.FontWeight.BOLD, text_align=ft.TextAlign.CENTER),
                ft.Text("Entra con tu nombre de usuario para ver tu panel.", color=ft.Colors.ON_SURFACE_VARIANT,
                        text_align=ft.TextAlign.CENTER),
                ft.Container(height=4),
                Tarjeta(
                    ft.Column(
                        [ancho_completo(self.usuario), ancho_completo(self.password), self.aviso, self.boton],
                        spacing=16,
                        tight=True,
                        horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                    ),
                    padding=20,
                ),
            ],
            # STRETCH: la tarjeta ocupa todo el ancho de la columna (máximo 400 px) y
            # dentro de ella los campos y el botón se estiran al mismo ancho.
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            width=400,
            tight=True,
            spacing=10,
            scroll=ft.ScrollMode.AUTO,
        )

    def _contenido_boton(self, cargando: bool) -> ft.Control:
        # El indicador de carga va dentro del botón, así el botón no cambia de tamaño ni se mueve.
        if cargando:
            return ft.Row([ft.ProgressRing(width=18, height=18, stroke_width=2.5), ft.Text("Entrando...")],
                          alignment=ft.MainAxisAlignment.CENTER, spacing=10, tight=True)
        return ft.Row([ft.Icon(ft.Icons.LOGIN, size=20), ft.Text("Entrar", weight=ft.FontWeight.W_600)],
                      alignment=ft.MainAxisAlignment.CENTER, spacing=8, tight=True)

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
        self.boton.content = self._contenido_boton(cargando=True)
        self.update()
        try:
            usuario = await self.app.auth.login(self.usuario.value, self.password.value)
        except ValidacionError as exc:
            errores = exc.errores_por_campo()
            # La API reporta las credenciales incorrectas en "username" (o "email").
            # El mensaje se muestra una sola vez, debajo del campo que falló; el aviso
            # sobre el botón solo se usa si el error no corresponde a ningún campo.
            error_usuario = errores.get("username") or errores.get("email")
            self.usuario.error = error_usuario
            self.password.error = errores.get("password")
            if error_usuario and "password" not in errores:
                self.password.value = ""
            if not (error_usuario or self.password.error):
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
            self.boton.content = self._contenido_boton(cargando=False)
        self.update()
