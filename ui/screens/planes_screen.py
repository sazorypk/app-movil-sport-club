"""Entidad de clasificación: planes.

El administrador (master) crea, edita y elimina planes. El miembro solo los
consulta: a él no se le ofrecen esas acciones (la API respondería 403).
"""

from __future__ import annotations

from typing import Optional

import flet as ft
import flet_charts as fch

import config
import validators
from models import Plan
from services.api_client import ApiError, NoAutorizadoError, SinPermisoError, ValidacionError
from ui import theme
from ui.components import (
    DialogoConfirmacion,
    Leyenda,
    TarjetaGrafico,
    TituloSeccion,
    ancho_completo,
    cerrar_dialogo,
    formato_moneda,
    mostrar_mensaje,
)
from ui.screens.base import PantallaBase


class FormularioPlan(ft.AlertDialog):
    def __init__(self, screen: "PlanesScreen", plan: Optional[Plan] = None):
        self.screen = screen
        self.app = screen.app
        self.plan = plan
        self.nombre = ft.TextField(label="Nombre", value=plan.name if plan else "", max_length=255,
                                   prefix_icon=ft.Icons.LABEL)
        self.descripcion = ft.TextField(label="Descripción", value=plan.description if plan else "",
                                        multiline=True, min_lines=2, max_lines=4, max_length=2000)
        self.precio = ft.TextField(label="Precio mensual", value=f"{plan.price:.0f}" if plan else "",
                                   keyboard_type=ft.KeyboardType.NUMBER, prefix_icon=ft.Icons.ATTACH_MONEY)
        self.limite = ft.TextField(label="Cantidad de disciplinas", value=str(plan.discipline_limit) if plan else "1",
                                   keyboard_type=ft.KeyboardType.NUMBER, prefix_icon=ft.Icons.SPORTS)
        self.todas = ft.Switch(label="Incluye todas las disciplinas",
                               value=plan.includes_all_disciplines if plan else False)
        self.activo = ft.Switch(label="Plan activo", value=plan.is_active if plan else True)
        self.guardando = ft.ProgressBar(visible=False)
        super().__init__(
            modal=True,
            title=ft.Text("Editar plan" if plan else "Nuevo plan"),
            content=ft.Column(
                [ancho_completo(self.nombre), ancho_completo(self.descripcion), ancho_completo(self.precio),
                 ancho_completo(self.limite), self.todas, self.activo, self.guardando],
                tight=True, spacing=10, width=420, scroll=ft.ScrollMode.AUTO,
            ),
            actions=[
                ft.TextButton("Cancelar", on_click=lambda e: cerrar_dialogo(self)),
                ft.FilledButton("Guardar", icon=ft.Icons.SAVE, on_click=self._validar),
            ],
        )

    def _validar(self, e):
        self.nombre.error = validators.validar_texto(self.nombre.value, "nombre", 3, 255)
        self.descripcion.error = validators.validar_texto(
            self.descripcion.value, "descripción", 5, 2000, obligatorio=False)
        self.precio.error = validators.validar_decimal(self.precio.value, "precio")
        self.limite.error = validators.validar_entero(
            self.limite.value, "cantidad de disciplinas", 1, len(config.DISCIPLINAS))
        if any([self.nombre.error, self.descripcion.error, self.precio.error, self.limite.error]):
            self.update()
            return
        accion = "guardar los cambios del" if self.plan else "crear el"
        self.app.page.show_dialog(DialogoConfirmacion(
            "Confirmar", f"¿Deseas {accion} plan \"{self.nombre.value.strip()}\"?", self._guardar,
            texto_confirmar="Sí, guardar",
        ))

    async def _guardar(self):
        self.guardando.visible = True
        self.update()
        datos = Plan(
            id=self.plan.id if self.plan else 0,
            name=self.nombre.value.strip(),
            description=(self.descripcion.value or "").strip(),
            price=validators.a_decimal(self.precio.value),
            is_active=bool(self.activo.value),
            includes_all_disciplines=bool(self.todas.value),
            discipline_limit=int(self.limite.value),
        )
        try:
            if self.plan:
                await self.app.planes.actualizar(datos)
            else:
                await self.app.planes.crear(datos)
        except ValidacionError as exc:
            errores = exc.errores_por_campo()
            self.nombre.error = errores.get("name")
            self.descripcion.error = errores.get("description")
            self.precio.error = errores.get("price")
            self.limite.error = errores.get("discipline_limit")
            if not errores:
                mostrar_mensaje(self.app.page, exc.mensaje, "error")
            self.guardando.visible = False
            self.update()
            return
        except NoAutorizadoError:
            return
        except SinPermisoError as exc:
            cerrar_dialogo(self)
            mostrar_mensaje(self.app.page, exc.mensaje, "alerta")
            return
        except ApiError as exc:
            self.guardando.visible = False
            self.update()
            mostrar_mensaje(self.app.page, exc.mensaje, "error")
            return
        cerrar_dialogo(self)
        mostrar_mensaje(self.app.page, "Plan guardado correctamente.", "exito")
        await self.screen.recargar_todo()


class PlanesScreen(PantallaBase):
    titulo = "Planes"
    icono = ft.Icons.CATEGORY

    def __init__(self, app):
        super().__init__(app)
        self.planes: list[Plan] = []
        self.busqueda = ft.TextField(label="Buscar plan", prefix_icon=ft.Icons.SEARCH, dense=True, expand=True,
                                     on_submit=self._filtrar, max_length=100)
        self.filtro_estado = ft.Dropdown(
            label="Estado", dense=True, width=160, value="",
            options=[ft.DropdownOption(key="", text="Todos"), ft.DropdownOption(key="1", text="Activos"),
                     ft.DropdownOption(key="0", text="Inactivos")],
            on_select=self._filtrar,
        )
        self.lista = ft.Column(spacing=8)

    async def cargar(self):
        await self.ejecutar(self._cargar_datos)

    async def recargar_todo(self):
        await self.ejecutar(self._cargar_datos, en_pantalla=False)

    async def _cargar_datos(self):
        self.planes = await self.app.planes.listar_todos()
        acciones = [ft.FilledButton("Nuevo plan", icon=ft.Icons.ADD, on_click=self._nuevo)] if self.es_master else []
        self.content = ft.Column(
            [
                TituloSeccion("Planes del club" if self.es_master else "Catálogo de planes", ft.Icons.CATEGORY, acciones),
                ft.ResponsiveRow([self._grafico_torta(), self._grafico_precios()], spacing=10, run_spacing=10),
                ft.Row([self.busqueda, self.filtro_estado]),
                self.lista,
            ],
            scroll=ft.ScrollMode.AUTO, spacing=12, expand=True,
        )
        self._pintar_lista(self.planes)
        self.update()

    def _grafico_torta(self) -> ft.Control:
        """PieChart: distribución de membresías por plan (clasificación)."""
        con_datos = [p for p in self.planes if (p.memberships_count or 0) > 0]
        total = sum(p.memberships_count or 0 for p in con_datos)
        if not con_datos:
            return TarjetaGrafico("Membresías por plan", ft.Icons.PIE_CHART,
                                  ft.Text("Aún no hay membresías registradas."), alto=60)
        secciones = []
        leyenda = []
        for i, plan in enumerate(con_datos):
            color = theme.COLORES_SERIES[i % len(theme.COLORES_SERIES)]
            porcentaje = (plan.memberships_count or 0) / total * 100
            secciones.append(fch.PieChartSection(
                value=plan.memberships_count, color=color, radius=70,
                title=f"{porcentaje:.0f}%", title_style=ft.TextStyle(color=ft.Colors.WHITE, weight=ft.FontWeight.BOLD),
            ))
            leyenda.append((f"{plan.name} ({plan.memberships_count})", color))
        grafico = fch.PieChart(sections=secciones, sections_space=2, center_space_radius=30)
        return TarjetaGrafico("Membresías por plan", ft.Icons.PIE_CHART, grafico, Leyenda(leyenda))

    def _grafico_precios(self) -> ft.Control:
        """BarChart: membresías registradas por cada plan."""
        if not self.planes:
            return TarjetaGrafico("Registros por plan", ft.Icons.BAR_CHART, ft.Text("Sin planes."), alto=60)
        maximo = max([p.memberships_count or 0 for p in self.planes] + [1])
        grupos = [
            fch.BarChartGroup(x=i, rods=[fch.BarChartRod(
                to_y=p.memberships_count or 0, width=18, border_radius=4,
                color=theme.COLORES_SERIES[i % len(theme.COLORES_SERIES)],
                tooltip=f"{p.name}: {p.memberships_count or 0}",
            )])
            for i, p in enumerate(self.planes)
        ]
        grafico = fch.BarChart(
            groups=grupos, max_y=maximo + 1,
            left_axis=fch.ChartAxis(label_size=30),
            bottom_axis=fch.ChartAxis(labels=[
                fch.ChartAxisLabel(value=i, label=ft.Text(p.name[:8], size=10)) for i, p in enumerate(self.planes)
            ], label_size=24),
        )
        return TarjetaGrafico("Registros por plan", ft.Icons.BAR_CHART, grafico)

    def _pintar_lista(self, planes: list[Plan]):
        self.lista.controls = [self._tarjeta(p) for p in planes] or [ft.Text("No hay planes con esos filtros.")]

    async def _filtrar(self, e=None):
        """Búsqueda y filtro usando los parámetros de la API (search, is_active)."""
        error = validators.validar_busqueda(self.busqueda.value)
        self.busqueda.error = error
        if error:
            self.update()
            return

        async def accion():
            estado = self.filtro_estado.value
            resultado = await self.app.planes.listar(
                per_page=50, search=(self.busqueda.value or "").strip() or None,
                is_active=None if not estado else estado == "1",
            )
            self._pintar_lista(resultado.items)
            self.update()

        await self.ejecutar(accion, en_pantalla=False)

    def _tarjeta(self, p: Plan) -> ft.Control:
        acciones = []
        if self.es_master:
            acciones = [
                ft.IconButton(ft.Icons.EDIT, tooltip="Editar", on_click=lambda e, p=p: self._editar(p)),
                ft.IconButton(ft.Icons.DELETE, tooltip="Eliminar", icon_color=theme.ERROR,
                              on_click=lambda e, p=p: self._eliminar(p)),
            ]
        acciones.append(ft.TextButton("Ver membresías", icon=ft.Icons.LIST,
                                      on_click=lambda e, p=p: self.app.page.run_task(self.app.navegar, "historial", p.id)))
        disciplinas = "Todas las disciplinas" if p.includes_all_disciplines else f"{p.discipline_limit} disciplina(s)"
        return ft.Card(content=ft.Container(padding=12, content=ft.Column([
            ft.Row([
                ft.Icon(ft.Icons.WORKSPACE_PREMIUM, color=ft.Colors.PRIMARY),
                ft.Text(p.name, weight=ft.FontWeight.BOLD, expand=True),
                ft.Text(formato_moneda(p.price), weight=ft.FontWeight.BOLD, color=theme.EXITO),
            ]),
            ft.Text(p.description or "Sin descripción", size=13),
            ft.Row([
                ft.Text(f"{disciplinas} · {p.memberships_count or 0} membresías", size=12,
                        color=ft.Colors.ON_SURFACE_VARIANT, expand=True),
                ft.Text("Activo" if p.is_active else "Inactivo", size=12,
                        color=theme.EXITO if p.is_active else theme.ERROR),
            ]),
            ft.Row(acciones, alignment=ft.MainAxisAlignment.END, wrap=True),
        ], spacing=4)))

    def _nuevo(self, e):
        self.app.page.show_dialog(FormularioPlan(self))

    def _editar(self, p: Plan):
        self.app.page.show_dialog(FormularioPlan(self, p))

    def _eliminar(self, p: Plan):
        async def confirmar():
            async def accion():
                mensaje = await self.app.planes.eliminar(p.id)
                mostrar_mensaje(self.app.page, mensaje, "exito")
                await self._cargar_datos()
            await self.ejecutar(accion, en_pantalla=False)

        self.app.page.show_dialog(DialogoConfirmacion(
            "Eliminar plan", f"¿Seguro que deseas eliminar el plan \"{p.name}\"? Solo se puede si no tiene membresías.",
            confirmar, texto_confirmar="Sí, eliminar", peligroso=True,
        ))
