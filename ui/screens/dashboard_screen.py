"""Dashboard: indicadores clave, comparativo del mes, tendencia y últimos registros."""

from __future__ import annotations

import asyncio

import flet as ft
import flet_charts as fch

from services import alertas_service
from services.dashboard_service import etiqueta_mes, ingresos_por_mes, membresias_por_mes, ultimos_meses
from ui import theme
from ui.components import (
    EstadoChip,
    Tarjeta,
    Leyenda,
    TarjetaGrafico,
    TarjetaIndicador,
    TituloSeccion,
    formato_fecha,
    formato_moneda,
)
from ui.screens.base import PantallaBase

# Nombre legible e ícono de cada indicador que devuelve GET /dashboard.
INDICADORES = {
    "total_members": ("Socios", ft.Icons.GROUPS, theme.INFO, "n"),
    "active_memberships": ("Membresías activas", ft.Icons.CHECK_CIRCLE, theme.EXITO, "n"),
    "pending_memberships": ("Pendientes de pago", ft.Icons.HOURGLASS_TOP, theme.ALERTA, "n"),
    "active_plans": ("Planes activos", ft.Icons.CATEGORY, theme.INDIGO, "n"),
    "active_sedes": ("Sedes activas", ft.Icons.LOCATION_CITY, theme.TEAL, "n"),
    "total_simulated_revenue": ("Ingresos totales", ft.Icons.ATTACH_MONEY, theme.EXITO, "$"),
    "pending_privacy_requests": ("Solicitudes de privacidad", ft.Icons.PRIVACY_TIP, theme.ERROR, "n"),
    "has_active_membership": ("Membresía activa", ft.Icons.VERIFIED, theme.EXITO, "bool"),
    "memberships_count": ("Mis membresías", ft.Icons.CARD_MEMBERSHIP, theme.INFO, "n"),
    "total_paid": ("Total pagado", ft.Icons.PAID, theme.EXITO, "$"),
    "active_plans_available": ("Planes disponibles", ft.Icons.CATEGORY, theme.INDIGO, "n"),
    "active_sedes_available": ("Sedes disponibles", ft.Icons.LOCATION_CITY, theme.TEAL, "n"),
}


def _formatear(valor, tipo: str) -> str:
    if tipo == "$":
        return formato_moneda(float(valor or 0))
    if tipo == "bool":
        return "Sí" if valor else "No"
    return str(valor)


def _variacion(actual: float, anterior: float) -> str:
    if anterior == 0:
        return "Sin datos del mes anterior" if actual == 0 else "Nuevo frente al mes anterior"
    cambio = (actual - anterior) / anterior * 100
    signo = "+" if cambio >= 0 else ""
    return f"{signo}{cambio:.0f}% frente al mes anterior"


class DashboardScreen(PantallaBase):
    titulo = "Dashboard"
    icono = ft.Icons.DASHBOARD

    async def cargar(self):
        await self.ejecutar(self._cargar_datos)

    async def _cargar_datos(self):
        resumen, membresias, pagos = await asyncio.gather(
            self.app.dashboard.resumen(),
            self.app.membresias.listar_todas(),
            self.app.pagos.listar_todos(),
        )
        meses = ultimos_meses()
        por_mes = membresias_por_mes(membresias, meses)
        ingresos = ingresos_por_mes(pagos, meses)
        alertas = alertas_service.alertas_activas(membresias)

        tarjetas = [
            TarjetaIndicador(nombre, _formatear(valor, tipo), icono, color)
            for clave, valor in (resumen.get("metrics") or {}).items()
            for nombre, icono, color, tipo in [INDICADORES.get(clave, (clave, ft.Icons.INSIGHTS, theme.INFO, "n"))]
        ]

        # Comparativo del mes actual frente al anterior.
        actual, anterior = meses[-1], meses[-2]
        comparativo = [
            TarjetaIndicador(
                "Membresías nuevas este mes", str(por_mes[actual]["nuevas"]), ft.Icons.TRENDING_UP, theme.INFO,
                _variacion(por_mes[actual]["nuevas"], por_mes[anterior]["nuevas"]),
            ),
            TarjetaIndicador(
                "Ingresos este mes", formato_moneda(ingresos[actual]), ft.Icons.ATTACH_MONEY, theme.EXITO,
                _variacion(ingresos[actual], ingresos[anterior]),
            ),
        ]

        controles: list[ft.Control] = [
            TituloSeccion(f"Hola, {self.usuario.name}", ft.Icons.WAVING_HAND,
                          [ft.IconButton(ft.Icons.REFRESH, tooltip="Actualizar", on_click=self._recargar)]),
            ft.Text(f"Rol: {self.usuario.rol_legible}", color=ft.Colors.ON_SURFACE_VARIANT),
        ]
        if alertas:
            controles.append(self._aviso_alertas(len(alertas)))
        controles += [
            ft.ResponsiveRow(tarjetas, spacing=10, run_spacing=10),
            TituloSeccion("Comparativo del mes", ft.Icons.COMPARE_ARROWS),
            ft.ResponsiveRow(comparativo, spacing=10, run_spacing=10),
            ft.ResponsiveRow(
                [self._grafico_barras(meses, por_mes), self._grafico_linea(meses, ingresos)],
                spacing=10, run_spacing=10,
            ),
            TituloSeccion("Últimos registros", ft.Icons.HISTORY),
            self._ultimos(membresias[:5]),
        ]
        self.content = ft.Column(controles, scroll=ft.ScrollMode.AUTO, spacing=14, expand=True)
        self.update()

    def _aviso_alertas(self, cantidad: int) -> ft.Control:
        return ft.Container(
            content=ft.Row(
                [
                    ft.Icon(ft.Icons.NOTIFICATIONS_ACTIVE, color=theme.ALERTA),
                    ft.Text(f"Hay {cantidad} alerta(s) de vencimiento o pago pendiente.", expand=True),
                    ft.TextButton("Ver alertas", on_click=lambda e: self.app.page.run_task(self.app.navegar, "alertas")),
                ]
            ),
            padding=12,
            border_radius=12,
            bgcolor=ft.Colors.with_opacity(0.14, theme.ALERTA),
            border=ft.Border.all(1, ft.Colors.with_opacity(0.35, theme.ALERTA)),
        )

    def _grafico_barras(self, meses, por_mes) -> ft.Control:
        """BarChart: comparativo de membresías nuevas y activadas por mes."""
        maximo = max([por_mes[m]["nuevas"] for m in meses] + [1])
        grupos = [
            fch.BarChartGroup(
                x=i,
                rods=[
                    fch.BarChartRod(to_y=por_mes[m]["nuevas"], width=10, color=theme.COLORES_SERIES[0],
                                    border_radius=3, tooltip=f"Nuevas: {por_mes[m]['nuevas']}"),
                    fch.BarChartRod(to_y=por_mes[m]["active"], width=10, color=theme.EXITO,
                                    border_radius=3, tooltip=f"Activas: {por_mes[m]['active']}"),
                    fch.BarChartRod(to_y=por_mes[m]["cancelled"], width=10, color=theme.ERROR,
                                    border_radius=3, tooltip=f"Canceladas: {por_mes[m]['cancelled']}"),
                ],
            )
            for i, m in enumerate(meses)
        ]
        grafico = fch.BarChart(
            groups=grupos,
            max_y=maximo + 1,
            left_axis=fch.ChartAxis(label_size=30),
            bottom_axis=fch.ChartAxis(
                labels=[fch.ChartAxisLabel(value=i, label=ft.Text(etiqueta_mes(m), size=11)) for i, m in enumerate(meses)],
                label_size=24,
            ),
            horizontal_grid_lines=fch.ChartGridLines(color=ft.Colors.OUTLINE_VARIANT, width=0.5),
        )
        leyenda = Leyenda([("Nuevas", theme.COLORES_SERIES[0]), ("Activas", theme.EXITO), ("Canceladas", theme.ERROR)])
        return TarjetaGrafico("Membresías por mes", ft.Icons.BAR_CHART, grafico, leyenda)

    def _grafico_linea(self, meses, ingresos) -> ft.Control:
        """LineChart: tendencia del indicador principal (ingresos) en los últimos meses."""
        maximo = max(list(ingresos.values()) + [1])
        grafico = fch.LineChart(
            data_series=[
                fch.LineChartData(
                    points=[
                        fch.LineChartDataPoint(x=i, y=ingresos[m], tooltip=formato_moneda(ingresos[m]))
                        for i, m in enumerate(meses)
                    ],
                    color=theme.EXITO,
                    stroke_width=3,
                    curved=True,
                    point=True,
                    below_line_bgcolor=ft.Colors.with_opacity(0.15, theme.EXITO),
                )
            ],
            min_y=0,
            max_y=maximo * 1.2,
            left_axis=fch.ChartAxis(show_labels=False),
            bottom_axis=fch.ChartAxis(
                labels=[fch.ChartAxisLabel(value=i, label=ft.Text(etiqueta_mes(m), size=11)) for i, m in enumerate(meses)],
                label_size=24,
            ),
            horizontal_grid_lines=fch.ChartGridLines(color=ft.Colors.OUTLINE_VARIANT, width=0.5),
        )
        return TarjetaGrafico("Tendencia de ingresos", ft.Icons.SHOW_CHART, grafico)

    def _ultimos(self, membresias) -> ft.Control:
        if not membresias:
            return ft.Text("Todavía no hay membresías registradas.")
        return Tarjeta(ft.Column(
            [
                ft.ListTile(
                    leading=ft.Icon(ft.Icons.CARD_MEMBERSHIP, color=ft.Colors.ON_SURFACE_VARIANT),
                    title=ft.Text(f"#{m.id} · {m.plan_nombre}"),
                    subtitle=ft.Text(f"{m.socio_nombre} · {m.sede_nombre} · {formato_fecha(m.created_at)}"),
                    trailing=EstadoChip(alertas_service.estado_calculado(m)),
                )
                for m in membresias
            ],
            spacing=0,
        ), padding=ft.Padding.symmetric(vertical=4))
