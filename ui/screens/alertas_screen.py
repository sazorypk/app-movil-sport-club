"""Regla de negocio especial: alertas de vencimiento y pago pendiente."""

from __future__ import annotations

import flet as ft

import config
from models import EventoRegla
from services import alertas_service
from ui import theme
from ui.components import EstadoChip, Tarjeta, TarjetaIndicador, TituloSeccion, formato_fecha
from ui.screens.base import PantallaBase


class AlertasScreen(PantallaBase):
    titulo = "Alertas"
    icono = ft.Icons.NOTIFICATIONS

    def __init__(self, app):
        super().__init__(app)
        self.eventos: list[EventoRegla] = []
        self.filtro = ft.Dropdown(
            label="Tipo de evento", dense=True, value="", width=220, leading_icon=ft.Icons.FILTER_LIST,
            options=[ft.DropdownOption(key="", text="Todos")] + [
                ft.DropdownOption(key=k, text=theme.estado(k)[0])
                for k in ("vencida", "por_vencer", "pago_pendiente", "activada", "cancelada")
            ],
            on_select=self._filtrar,
        )
        self.lista_historial = ft.Column(spacing=0)

    async def cargar(self):
        await self.ejecutar(self._cargar_datos)

    async def _cargar_datos(self):
        membresias = await self.app.membresias.listar_todas()
        activas = alertas_service.alertas_activas(membresias)
        self.eventos = alertas_service.historial_eventos(membresias)
        conteo = {k: sum(1 for a in activas if a.tipo == k) for k in ("vencida", "por_vencer", "pago_pendiente")}

        regla = ft.Container(
            content=ft.Column([
                ft.Row([ft.Icon(ft.Icons.RULE, color=ft.Colors.PRIMARY),
                        ft.Text("Regla de negocio", weight=ft.FontWeight.BOLD)]),
                ft.Text(
                    f"• Una membresía activa que vence en {config.DIAS_ALERTA_VENCIMIENTO} días o menos pasa a "
                    f"\"Por vencer\".\n"
                    "• Si la fecha de fin ya pasó, su estado automático es \"Vencida\".\n"
                    f"• Una membresía pendiente con más de {config.DIAS_MAX_PENDIENTE} días sin pago genera "
                    "\"Pago pendiente\".",
                    size=13,
                ),
            ], spacing=6),
            padding=14, border_radius=14, bgcolor=ft.Colors.with_opacity(0.06, ft.Colors.PRIMARY),
            border=ft.Border.all(1, ft.Colors.with_opacity(0.2, ft.Colors.PRIMARY)),
        )

        self.content = ft.Column(
            [
                TituloSeccion("Alertas de membresías", ft.Icons.NOTIFICATIONS_ACTIVE,
                              [ft.IconButton(ft.Icons.REFRESH, tooltip="Actualizar", on_click=self._recargar)]),
                regla,
                ft.ResponsiveRow([
                    TarjetaIndicador("Vencidas", str(conteo["vencida"]), ft.Icons.EVENT_BUSY, theme.ERROR),
                    TarjetaIndicador("Por vencer", str(conteo["por_vencer"]), ft.Icons.NOTIFICATIONS_ACTIVE,
                                     theme.ALERTA),
                    TarjetaIndicador("Pago pendiente", str(conteo["pago_pendiente"]), ft.Icons.PAYMENTS, theme.ALERTA),
                ], spacing=10, run_spacing=10),
                TituloSeccion("Alertas activas", ft.Icons.WARNING_AMBER),
                Tarjeta(ft.Column([self._item(a, resaltar=True) for a in activas] or [
                    ft.Text("No hay alertas activas. ¡Todo al día!", color=theme.EXITO)], spacing=4), padding=8),
                TituloSeccion("Historial de eventos", ft.Icons.HISTORY, [self.filtro]),
                Tarjeta(self.lista_historial, padding=8),
            ],
            scroll=ft.ScrollMode.AUTO, spacing=12, expand=True,
        )
        self._pintar_historial()
        self.update()

    def _item(self, evento: EventoRegla, resaltar: bool = False) -> ft.Control:
        _, color, icono = theme.estado(evento.tipo)
        socio = f" · {evento.socio}" if self.es_master and evento.socio else ""
        return ft.Container(
            content=ft.ListTile(
                leading=ft.Icon(icono, color=color),
                title=ft.Text(evento.descripcion),
                subtitle=ft.Text(f"{formato_fecha(evento.fecha)}{socio}"),
                trailing=EstadoChip(evento.tipo),
            ),
            bgcolor=ft.Colors.with_opacity(0.08, color) if resaltar else None,
            border_radius=10,
        )

    def _pintar_historial(self):
        tipo = self.filtro.value
        eventos = [e for e in self.eventos if not tipo or e.tipo == tipo]
        self.lista_historial.controls = [self._item(e) for e in eventos] or [ft.Text("Sin eventos registrados.")]

    def _filtrar(self, e):
        self._pintar_historial()
        self.update()
