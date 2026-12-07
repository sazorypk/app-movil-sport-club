"""Gestión de la entidad principal: membresías.

Permite crear, editar, pagar y cancelar/eliminar membresías, filtrar por plan
(clasificación) y ver totales acumulados.
"""

from __future__ import annotations

import asyncio

import flet as ft

import validators
from models import Membership
from services import alertas_service
from ui import theme
from ui.components import (
    BarraPaginacion,
    DialogoConfirmacion,
    EstadoChip,
    TarjetaIndicador,
    TituloSeccion,
    formato_fecha,
    formato_moneda,
    mostrar_mensaje,
)
from ui.screens.base import PantallaBase
from ui.screens.membresia_form import FormularioMembresia


class MembresiasScreen(PantallaBase):
    titulo = "Membresías"
    icono = ft.Icons.CARD_MEMBERSHIP

    def __init__(self, app):
        super().__init__(app)
        self.planes = []
        self.sedes = []
        self.pagina = 1
        self.filtro_plan = ft.Dropdown(label="Plan", leading_icon=ft.Icons.CATEGORY, dense=True,
                                       on_select=self._filtrar, expand=True)
        self.busqueda = ft.TextField(label="Buscar por plan, sede o socio", prefix_icon=ft.Icons.SEARCH,
                                     dense=True, expand=True, on_submit=self._filtrar, max_length=100)
        self.lista = ft.Column(spacing=8)
        self.totales = ft.ResponsiveRow(spacing=10, run_spacing=10)
        self.paginacion = BarraPaginacion(self._ir_a_pagina)
        self.progreso = ft.ProgressBar(visible=False)

    async def cargar(self):
        await self.ejecutar(self._cargar_catalogos)

    async def _cargar_catalogos(self):
        self.planes, self.sedes, todas = await asyncio.gather(
            self.app.planes.listar_todos(),
            self.app.sedes.listar_todas(),
            self.app.membresias.listar_todas(),
        )
        self.filtro_plan.options = [ft.DropdownOption(key="", text="Todos los planes")] + [
            ft.DropdownOption(key=str(p.id), text=p.name) for p in self.planes
        ]
        self._calcular_totales(todas)
        self.content = ft.Column(
            [
                TituloSeccion(
                    "Mis membresías" if not self.es_master else "Membresías del club",
                    ft.Icons.CARD_MEMBERSHIP,
                    [ft.FilledButton("Nueva", icon=ft.Icons.ADD, on_click=self._nueva)],
                ),
                self.totales,
                ft.Row([self.filtro_plan, self.busqueda]),
                self.progreso,
                self.lista,
                self.paginacion,
            ],
            scroll=ft.ScrollMode.AUTO,
            spacing=12,
            expand=True,
        )
        self.update()
        await self._cargar_pagina(1)

    def _calcular_totales(self, membresias: list[Membership]):
        """Totales acumulados del dominio: activas, pendientes y valor vendido."""
        activas = [m for m in membresias if alertas_service.estado_calculado(m) in ("active", "por_vencer")]
        pendientes = [m for m in membresias if m.status == "pending"]
        valor = sum(m.price_at_signup for m in membresias if m.status in ("active",))
        self.totales.controls = [
            TarjetaIndicador("Total", str(len(membresias)), ft.Icons.FUNCTIONS, theme.INFO),
            TarjetaIndicador("Vigentes", str(len(activas)), ft.Icons.CHECK_CIRCLE, theme.EXITO),
            TarjetaIndicador("Pendientes", str(len(pendientes)), ft.Icons.HOURGLASS_TOP, theme.ALERTA),
            TarjetaIndicador("Valor vigente", formato_moneda(valor), ft.Icons.ATTACH_MONEY, theme.EXITO),
        ]

    async def _filtrar(self, e=None):
        error = validators.validar_busqueda(self.busqueda.value)
        self.busqueda.error_text = error
        if error:
            self.update()
            return
        await self._cargar_pagina(1)

    async def _ir_a_pagina(self, pagina: int):
        await self._cargar_pagina(pagina)

    async def _cargar_pagina(self, pagina: int):
        self.progreso.visible = True
        self.update()

        async def accion():
            resultado = await self.app.membresias.listar(
                page=pagina,
                plan_id=int(self.filtro_plan.value) if self.filtro_plan.value else None,
                search=(self.busqueda.value or "").strip() or None,
            )
            self.pagina = resultado.current_page
            self.lista.controls = [self._tarjeta(m) for m in resultado.items] or [
                ft.Text("No hay membresías con esos filtros.", color=ft.Colors.ON_SURFACE_VARIANT)
            ]
            self.paginacion.actualizar(resultado.current_page, resultado.last_page, resultado.total)

        await self.ejecutar(accion, reintentar=lambda e: self.page.run_task(self._cargar_pagina, pagina),
                            en_pantalla=False)
        self.progreso.visible = False
        self.update()

    def _tarjeta(self, m: Membership) -> ft.Control:
        estado = alertas_service.estado_calculado(m)
        acciones = []
        if m.status == "pending":
            acciones.append(ft.IconButton(ft.Icons.PAYMENTS, tooltip="Registrar pago", icon_color=theme.EXITO,
                                          on_click=lambda e, m=m: self._pagar(m)))
        if m.status != "cancelled":
            acciones.append(ft.IconButton(ft.Icons.EDIT, tooltip="Editar", on_click=lambda e, m=m: self._editar(m)))
            acciones.append(ft.IconButton(ft.Icons.DELETE, tooltip="Cancelar / eliminar", icon_color=theme.ERROR,
                                          on_click=lambda e, m=m: self._eliminar(m)))
        disciplinas = ", ".join(m.disciplines) if m.disciplines else "Todas las disciplinas"
        return ft.Card(
            content=ft.Container(
                padding=12,
                content=ft.Column(
                    [
                        ft.Row([
                            ft.Icon(ft.Icons.SPORTS, color=ft.Colors.PRIMARY),
                            ft.Text(f"#{m.id} · {m.plan_nombre}", weight=ft.FontWeight.BOLD, expand=True),
                            EstadoChip(estado),
                        ]),
                        ft.Text(f"Socio: {m.socio_nombre}", visible=self.es_master),
                        ft.Text(f"Sede: {m.sede_nombre} · {disciplinas}", size=13),
                        ft.Text(
                            f"Valor: {formato_moneda(m.price_at_signup)} · Inicio: {formato_fecha(m.start_date)}"
                            f" · Vence: {formato_fecha(m.end_date)}",
                            size=12, color=ft.Colors.ON_SURFACE_VARIANT,
                        ),
                        ft.Row(acciones, alignment=ft.MainAxisAlignment.END),
                    ],
                    spacing=4,
                ),
            )
        )

    async def _refrescar(self):
        """Tras crear, editar o eliminar se actualizan totales y listado."""
        await self.ejecutar(self._cargar_catalogos)

    def _nueva(self, e):
        planes_activos = [p for p in self.planes if p.is_active]
        self.app.page.show_dialog(FormularioMembresia(self.app, planes_activos, self.sedes, self._refrescar))

    def _editar(self, m: Membership):
        self.app.page.show_dialog(FormularioMembresia(self.app, self.planes, self.sedes, self._refrescar, m))

    def _pagar(self, m: Membership):
        async def confirmar():
            async def accion():
                pago = await self.app.pagos.registrar(m.id)
                mostrar_mensaje(self.app.page, f"Pago {pago.reference} registrado. La membresía quedó activa.", "exito")
                await self._cargar_catalogos()
            await self.ejecutar(accion, en_pantalla=False)

        self.app.page.show_dialog(DialogoConfirmacion(
            "Registrar pago",
            f"Se registrará un pago simulado por {formato_moneda(m.price_at_signup)} y la membresía #{m.id} se activará por un mes.",
            confirmar,
            texto_confirmar="Pagar",
        ))

    def _eliminar(self, m: Membership):
        async def confirmar():
            async def accion():
                mensaje = await self.app.membresias.eliminar(m.id)
                mostrar_mensaje(self.app.page, mensaje, "exito")
                await self._cargar_catalogos()
            await self.ejecutar(accion, en_pantalla=False)

        self.app.page.show_dialog(DialogoConfirmacion(
            "Cancelar membresía",
            f"¿Seguro que deseas cancelar la membresía #{m.id}? Si tiene pagos se marcará como cancelada; "
            "si no, se eliminará.",
            confirmar,
            texto_confirmar="Sí, cancelar",
            peligroso=True,
        ))
