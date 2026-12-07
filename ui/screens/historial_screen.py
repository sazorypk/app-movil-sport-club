"""Historial de registros: DataTable paginada con filtros de la API y columnas ordenables."""

from __future__ import annotations

import asyncio
from typing import Optional

import flet as ft

import validators
from models import Membership
from services import alertas_service
from ui import theme
from ui.components import (
    BarraPaginacion,
    CampoFecha,
    DialogoConfirmacion,
    EstadoChip,
    Tarjeta,
    TituloSeccion,
    formato_fecha,
    formato_moneda,
    mostrar_mensaje,
)
from ui.screens.base import PantallaBase
from ui.screens.membresia_form import FormularioMembresia

# (título de la columna, función para ordenar)
COLUMNAS = [
    ("ID", lambda m: m.id),
    ("Socio", lambda m: m.socio_nombre.lower()),
    ("Plan", lambda m: m.plan_nombre.lower()),
    ("Sede", lambda m: m.sede_nombre.lower()),
    ("Estado", lambda m: m.status),
    ("Valor", lambda m: m.price_at_signup),
    ("Creada", lambda m: m.created_at.timestamp() if m.created_at else 0),
    ("Vence", lambda m: m.end_date.toordinal() if m.end_date else 0),
]


class HistorialScreen(PantallaBase):
    titulo = "Historial"
    icono = ft.Icons.TABLE_CHART

    def __init__(self, app, plan_id: Optional[int] = None):
        super().__init__(app)
        self.plan_inicial = plan_id
        self.planes = []
        self.sedes = []
        self.registros: list[Membership] = []
        self.busqueda = ft.TextField(label="Descripción (plan, sede o socio)", prefix_icon=ft.Icons.SEARCH,
                                     dense=True, max_length=100, on_submit=self._filtrar, col={"xs": 12, "md": 6})
        self.filtro_estado = ft.Dropdown(
            label="Estado", dense=True, value="", leading_icon=ft.Icons.FLAG, col={"xs": 6, "md": 3},
            options=[
                ft.DropdownOption(key="", text="Todos"),
                ft.DropdownOption(key="pending", text="Pendiente"),
                ft.DropdownOption(key="active", text="Activa"),
                ft.DropdownOption(key="cancelled", text="Cancelada"),
            ],
        )
        self.filtro_plan = ft.Dropdown(label="Plan", dense=True, leading_icon=ft.Icons.CATEGORY, col={"xs": 6, "md": 3})
        self.filtro_sede = ft.Dropdown(label="Sede", dense=True, leading_icon=ft.Icons.LOCATION_ON, col={"xs": 6, "md": 4})
        self.desde = CampoFecha("Desde", col={"xs": 12, "md": 4})
        self.hasta = CampoFecha("Hasta", col={"xs": 12, "md": 4})
        self.error_fechas = ft.Text("", color=ft.Colors.ERROR, visible=False)
        self.tabla = ft.DataTable(
            columns=[ft.DataColumn(ft.Text(nombre), numeric=nombre in ("ID", "Valor"), on_sort=self._ordenar)
                     for nombre, _ in COLUMNAS] + [ft.DataColumn(ft.Text("Acciones"))],
            rows=[],
            sort_column_index=0,
            sort_ascending=False,
            heading_row_color=ft.Colors.with_opacity(0.04, ft.Colors.ON_SURFACE),
            column_spacing=18,
        )
        self.paginacion = BarraPaginacion(self._cargar_pagina)
        self.progreso = ft.ProgressBar(visible=False)

    async def cargar(self):
        await self.ejecutar(self._cargar_catalogos)

    async def _cargar_catalogos(self):
        self.planes, self.sedes = await asyncio.gather(
            self.app.planes.listar_todos(), self.app.sedes.listar_todas(solo_activas=False)
        )
        self.filtro_plan.options = [ft.DropdownOption(key="", text="Todos")] + [
            ft.DropdownOption(key=str(p.id), text=p.name) for p in self.planes]
        self.filtro_sede.options = [ft.DropdownOption(key="", text="Todas")] + [
            ft.DropdownOption(key=str(s.id), text=s.name) for s in self.sedes]
        if self.plan_inicial:
            self.filtro_plan.value = str(self.plan_inicial)
        self.content = ft.Column(
            [
                TituloSeccion("Historial de membresías", ft.Icons.TABLE_CHART),
                ft.ResponsiveRow([
                    self.busqueda, self.filtro_estado, self.filtro_plan, self.filtro_sede, self.desde, self.hasta,
                    ft.Row([
                        ft.FilledButton("Filtrar", icon=ft.Icons.FILTER_ALT, on_click=self._filtrar),
                        ft.TextButton("Limpiar", icon=ft.Icons.FILTER_ALT_OFF, on_click=self._limpiar),
                    ], col={"xs": 12, "md": 4}),
                ], spacing=8, run_spacing=8),
                self.error_fechas,
                self.progreso,
                Tarjeta(ft.Row([self.tabla], scroll=ft.ScrollMode.AUTO), padding=ft.Padding.symmetric(vertical=6)),
                self.paginacion,
            ],
            scroll=ft.ScrollMode.AUTO, spacing=12, expand=True,
        )
        self.update()
        await self._cargar_pagina(1)

    async def _filtrar(self, e=None):
        self.busqueda.error = validators.validar_busqueda(self.busqueda.value)
        error_fechas = validators.validar_rango_fechas(self.desde.valor, self.hasta.valor)
        self.error_fechas.value = error_fechas or ""
        self.error_fechas.visible = bool(error_fechas)
        if self.busqueda.error or error_fechas:
            self.update()
            return
        await self._cargar_pagina(1)

    async def _limpiar(self, e):
        self.busqueda.value = ""
        self.busqueda.error = None
        self.filtro_estado.value = ""
        self.filtro_plan.value = ""
        self.filtro_sede.value = ""
        self.desde.valor = self.hasta.valor = None
        self.desde.campo.value = self.hasta.campo.value = ""
        self.error_fechas.visible = False
        await self._cargar_pagina(1)

    async def _cargar_pagina(self, pagina: int):
        self.progreso.visible = True
        self.update()

        async def accion():
            resultado = await self.app.membresias.listar(
                page=pagina,
                status=self.filtro_estado.value or None,
                plan_id=int(self.filtro_plan.value) if self.filtro_plan.value else None,
                sede_id=int(self.filtro_sede.value) if self.filtro_sede.value else None,
                desde=self.desde.valor,
                hasta=self.hasta.valor,
                search=(self.busqueda.value or "").strip() or None,
            )
            self.registros = resultado.items
            self._pintar()
            self.paginacion.actualizar(resultado.current_page, resultado.last_page, resultado.total)

        await self.ejecutar(accion, en_pantalla=False)
        self.progreso.visible = False
        self.update()

    def _ordenar(self, e: ft.DataColumnSortEvent):
        self.tabla.sort_column_index = e.column_index
        self.tabla.sort_ascending = e.ascending
        self._pintar()
        self.update()

    def _pintar(self):
        indice = self.tabla.sort_column_index or 0
        clave = COLUMNAS[indice][1]
        ordenados = sorted(self.registros, key=clave, reverse=not self.tabla.sort_ascending)
        self.tabla.rows = [self._fila(m) for m in ordenados]

    def _fila(self, m: Membership) -> ft.DataRow:
        editable = m.status != "cancelled"
        return ft.DataRow(cells=[
            ft.DataCell(ft.Text(str(m.id))),
            ft.DataCell(ft.Text(m.socio_nombre)),
            ft.DataCell(ft.Text(m.plan_nombre)),
            ft.DataCell(ft.Text(m.sede_nombre)),
            ft.DataCell(EstadoChip(alertas_service.estado_calculado(m))),
            ft.DataCell(ft.Text(formato_moneda(m.price_at_signup))),
            ft.DataCell(ft.Text(formato_fecha(m.created_at))),
            ft.DataCell(ft.Text(formato_fecha(m.end_date))),
            ft.DataCell(ft.Row([
                ft.IconButton(ft.Icons.EDIT, tooltip="Editar", disabled=not editable,
                              on_click=lambda e, m=m: self._editar(m)),
                ft.IconButton(ft.Icons.DELETE, tooltip="Cancelar / eliminar", icon_color=theme.ERROR,
                              disabled=not editable, on_click=lambda e, m=m: self._eliminar(m)),
            ], spacing=0)),
        ])

    async def _recargar_pagina(self):
        await self._cargar_pagina(self.paginacion.pagina)

    def _editar(self, m: Membership):
        self.app.page.show_dialog(FormularioMembresia(self.app, self.planes, self.sedes, self._recargar_pagina, m))

    def _eliminar(self, m: Membership):
        async def confirmar():
            async def accion():
                mensaje = await self.app.membresias.eliminar(m.id)
                mostrar_mensaje(self.app.page, mensaje, "exito")
                await self._cargar_pagina(self.paginacion.pagina)
            await self.ejecutar(accion, en_pantalla=False)

        self.app.page.show_dialog(DialogoConfirmacion(
            "Cancelar membresía", f"¿Seguro que deseas cancelar o eliminar la membresía #{m.id}?",
            confirmar, texto_confirmar="Sí, continuar", peligroso=True,
        ))
