"""Pagos registrados (opción del menú solo para el administrador)."""

from __future__ import annotations

import flet as ft

from models import Payment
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
import validators

METODOS = {"simulated": "Simulado", "card": "Tarjeta", "transfer": "Transferencia"}


class PagosScreen(PantallaBase):
    titulo = "Pagos"
    icono = ft.Icons.PAYMENTS

    def __init__(self, app):
        super().__init__(app)
        self.filtro_estado = ft.Dropdown(
            label="Estado", dense=True, value="", width=180, leading_icon=ft.Icons.FLAG,
            options=[ft.DropdownOption(key="", text="Todos"), ft.DropdownOption(key="paid", text="Pagado"),
                     ft.DropdownOption(key="pending", text="Pendiente"), ft.DropdownOption(key="voided", text="Anulado")],
            on_select=self._filtrar,
        )
        self.desde = CampoFecha("Pagado desde", on_change=self._filtrar, expand=True)
        self.hasta = CampoFecha("Pagado hasta", on_change=self._filtrar, expand=True)
        self.error_fechas = ft.Text("", color=ft.Colors.ERROR, visible=False)
        self.tabla = ft.DataTable(columns=[
            ft.DataColumn(ft.Text("ID"), numeric=True), ft.DataColumn(ft.Text("Referencia")),
            ft.DataColumn(ft.Text("Membresía")), ft.DataColumn(ft.Text("Valor"), numeric=True),
            ft.DataColumn(ft.Text("Método")), ft.DataColumn(ft.Text("Estado")),
            ft.DataColumn(ft.Text("Fecha")), ft.DataColumn(ft.Text("Acciones")),
        ], column_spacing=18, heading_row_color=ft.Colors.with_opacity(0.04, ft.Colors.ON_SURFACE))
        self.paginacion = BarraPaginacion(self._cargar_pagina)
        self.progreso = ft.ProgressBar(visible=False)

    async def cargar(self):
        self.content = ft.Column([
            TituloSeccion("Pagos registrados", ft.Icons.PAYMENTS),
            ft.Row([self.filtro_estado]), ft.Row([self.desde, self.hasta]), self.error_fechas,
            self.progreso, Tarjeta(ft.Row([self.tabla], scroll=ft.ScrollMode.AUTO), padding=ft.Padding.symmetric(vertical=6)), self.paginacion,
        ], scroll=ft.ScrollMode.AUTO, spacing=12, expand=True)
        self.update()
        await self._cargar_pagina(1)

    async def _filtrar(self, e=None):
        error = validators.validar_rango_fechas(self.desde.valor, self.hasta.valor)
        self.error_fechas.value = error or ""
        self.error_fechas.visible = bool(error)
        if error:
            self.update()
            return
        await self._cargar_pagina(1)

    async def _cargar_pagina(self, pagina: int):
        self.progreso.visible = True
        self.update()

        async def accion():
            resultado = await self.app.pagos.listar(page=pagina, status=self.filtro_estado.value or None,
                                                    desde=self.desde.valor, hasta=self.hasta.valor)
            self.tabla.rows = [self._fila(p) for p in resultado.items]
            self.paginacion.actualizar(resultado.current_page, resultado.last_page, resultado.total)

        await self.ejecutar(accion, en_pantalla=False)
        self.progreso.visible = False
        self.update()

    def _fila(self, p: Payment) -> ft.DataRow:
        return ft.DataRow(cells=[
            ft.DataCell(ft.Text(str(p.id))), ft.DataCell(ft.Text(p.reference)),
            ft.DataCell(ft.Text(f"#{p.membership_id}")), ft.DataCell(ft.Text(formato_moneda(p.amount))),
            ft.DataCell(ft.Text(METODOS.get(p.method, p.method))), ft.DataCell(EstadoChip(p.status)),
            ft.DataCell(ft.Text(formato_fecha(p.paid_at))),
            ft.DataCell(ft.IconButton(ft.Icons.BLOCK, tooltip="Anular pago", icon_color=theme.ERROR,
                                      disabled=p.status == "voided", on_click=lambda e, p=p: self._anular(p))),
        ])

    def _anular(self, p: Payment):
        async def confirmar():
            async def accion():
                await self.app.pagos.cambiar_estado(p.id, "voided")
                mostrar_mensaje(self.app.page, f"Pago {p.reference} anulado.", "exito")
                await self._cargar_pagina(self.paginacion.pagina)
            await self.ejecutar(accion, en_pantalla=False)

        self.app.page.show_dialog(DialogoConfirmacion(
            "Anular pago", f"¿Seguro que deseas anular el pago {p.reference} por {formato_moneda(p.amount)}?",
            confirmar, texto_confirmar="Sí, anular", peligroso=True,
        ))
