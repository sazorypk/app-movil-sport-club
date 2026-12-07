"""Información de la API pública: clima actual de cada sede (Open-Meteo vía backend)."""

from __future__ import annotations

import flet as ft

from models import Clima
from ui import theme
from ui.components import TarjetaIndicador, TituloSeccion, VistaCargando
from ui.screens.base import PantallaBase


class ClimaScreen(PantallaBase):
    titulo = "Clima de sedes"
    icono = ft.Icons.WB_SUNNY

    def __init__(self, app):
        super().__init__(app)
        self.sede = ft.Dropdown(label="Sede", leading_icon=ft.Icons.LOCATION_ON, on_select=self._consultar, expand=True)
        self.detalle = ft.Container()

    async def cargar(self):
        await self.ejecutar(self._cargar_sedes)

    async def _cargar_sedes(self):
        sedes = await self.app.sedes.listar_todas()
        self.sede.options = [ft.DropdownOption(key=str(s.id), text=s.name) for s in sedes]
        self.content = ft.Column(
            [
                TituloSeccion("Clima actual en las sedes", ft.Icons.WB_SUNNY),
                ft.Text("Datos de Open-Meteo, consultados a través de la API de Sport Club "
                        "(/sedes/{id}/clima) para saber si se puede entrenar al aire libre.",
                        size=13, color=ft.Colors.ON_SURFACE_VARIANT),
                ft.Row([self.sede, ft.IconButton(ft.Icons.REFRESH, tooltip="Consultar", on_click=self._consultar)]),
                self.detalle,
            ],
            scroll=ft.ScrollMode.AUTO, spacing=12, expand=True,
        )
        if sedes:
            self.sede.value = str(sedes[0].id)
            self.update()
            await self._consultar()
        else:
            self.detalle.content = ft.Text("No hay sedes activas.")
            self.update()

    async def _consultar(self, e=None):
        if not self.sede.value:
            return
        self.detalle.content = VistaCargando("Consultando el clima...")
        self.update()

        async def accion():
            clima = await self.app.clima.clima_sede(int(self.sede.value))
            self.detalle.content = self._vista(clima)

        await self.ejecutar(accion, en_pantalla=False)
        if isinstance(self.detalle.content, VistaCargando):
            self.detalle.content = ft.Text("No se pudo consultar el clima.", color=theme.ERROR)
        self.update()

    def _vista(self, clima: Clima) -> ft.Control:
        if not clima.available:
            return ft.Container(
                content=ft.Row([ft.Icon(ft.Icons.CLOUD_OFF, color=theme.ALERTA),
                                ft.Text(clima.message or "Servicio no disponible.", expand=True),
                                ft.TextButton("Reintentar", on_click=self._consultar)]),
                padding=12, border_radius=12, bgcolor=ft.Colors.with_opacity(0.15, theme.ALERTA),
            )
        apto = bool(clima.apto_aire_libre)
        return ft.Column([
            ft.Container(
                content=ft.Row([
                    ft.Icon(ft.Icons.CHECK_CIRCLE if apto else ft.Icons.UMBRELLA,
                            color=theme.EXITO if apto else theme.ALERTA),
                    ft.Text("Condiciones aptas para actividades al aire libre" if apto
                            else "Lluvia: se recomiendan actividades bajo techo", expand=True),
                ]),
                padding=12, border_radius=12,
                bgcolor=ft.Colors.with_opacity(0.12, theme.EXITO if apto else theme.ALERTA),
            ),
            ft.ResponsiveRow([
                TarjetaIndicador("Temperatura", f"{clima.temperatura} °C", ft.Icons.THERMOSTAT, ft.Colors.ORANGE_400),
                TarjetaIndicador("Humedad", f"{clima.humedad} %", ft.Icons.WATER_DROP, ft.Colors.LIGHT_BLUE_400),
                TarjetaIndicador("Precipitación", f"{clima.precipitacion} mm", ft.Icons.GRAIN, ft.Colors.BLUE_400),
                TarjetaIndicador("Viento", f"{clima.viento} km/h", ft.Icons.AIR, ft.Colors.TEAL_400),
            ], spacing=10, run_spacing=10),
            ft.Text(f"{clima.sede_nombre} · {clima.ciudad} · Fuente: {clima.source} · {clima.hora or ''}",
                    size=12, color=ft.Colors.ON_SURFACE_VARIANT),
        ], spacing=10)
