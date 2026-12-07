"""Formulario (Dialog) para crear o editar una membresía.

Lo usan la pantalla de membresías y la del historial.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Awaitable, Callable, Optional

import flet as ft

import config
import validators
from models import Membership, Plan, Sede
from services.api_client import ApiError, NoAutorizadoError, SinPermisoError, ValidacionError
from ui.components import DialogoConfirmacion, cerrar_dialogo, formato_moneda, mostrar_mensaje

if TYPE_CHECKING:
    from main import SportClubApp


class FormularioMembresia(ft.AlertDialog):
    def __init__(
        self,
        app: "SportClubApp",
        planes: list[Plan],
        sedes: list[Sede],
        on_guardado: Callable[[], Awaitable[None]],
        membresia: Optional[Membership] = None,
    ):
        self.app = app
        self.planes = {str(p.id): p for p in planes}
        self.membresia = membresia
        self._on_guardado = on_guardado
        editando = membresia is not None

        # Dropdowns cargados desde la API (no quemados en el código).
        self.plan = ft.Dropdown(
            label="Plan",
            leading_icon=ft.Icons.CATEGORY,
            options=[ft.DropdownOption(key=str(p.id), text=f"{p.name} · {formato_moneda(p.price)}") for p in planes],
            value=str(membresia.plan.id) if editando and membresia.plan else None,
            disabled=editando,  # La API no permite cambiar el plan de una membresía existente.
            on_select=self._plan_cambiado,
            expand=True,
        )
        self.sede = ft.Dropdown(
            label="Sede",
            leading_icon=ft.Icons.LOCATION_ON,
            options=[ft.DropdownOption(key=str(s.id), text=s.name) for s in sedes],
            value=str(membresia.sede.id) if editando and membresia.sede else None,
            on_select=self._sede_cambiada,
            expand=True,
        )
        self.estado = ft.Dropdown(
            label="Estado",
            leading_icon=ft.Icons.FLAG,
            options=[
                ft.DropdownOption(key="pending", text="Pendiente"),
                ft.DropdownOption(key="active", text="Activa"),
                ft.DropdownOption(key="cancelled", text="Cancelada"),
            ],
            value=membresia.status if editando else None,
            # Solo el administrador puede cambiar el estado: al miembro no se le ofrece.
            visible=editando and app.usuario.es_master,
            expand=True,
        )
        seleccion = set(membresia.disciplines) if editando else set()
        self.checks = [ft.Checkbox(label=d, value=d in seleccion) for d in config.DISCIPLINAS]
        self.ayuda_disciplinas = ft.Text("", size=12)
        self.error_disciplinas = ft.Text("", size=12, color=ft.Colors.ERROR, visible=False)
        self.bloque_disciplinas = ft.Column(
            [ft.Text("Disciplinas", weight=ft.FontWeight.W_600), self.ayuda_disciplinas,
             ft.Row(self.checks, wrap=True, spacing=4), self.error_disciplinas],
            spacing=4,
        )
        self.guardando = ft.ProgressBar(visible=False)
        super().__init__(
            modal=True,
            title=ft.Text("Editar membresía" if editando else "Nueva membresía"),
            content=ft.Column(
                [self.plan, self.sede, self.estado, self.bloque_disciplinas, self.guardando],
                tight=True,
                spacing=12,
                width=420,
                scroll=ft.ScrollMode.AUTO,
            ),
            actions=[
                ft.TextButton("Cancelar", on_click=lambda e: cerrar_dialogo(self)),
                ft.FilledButton("Guardar", icon=ft.Icons.SAVE, on_click=self._validar),
            ],
        )
        self._actualizar_disciplinas()

    @property
    def plan_seleccionado(self) -> Optional[Plan]:
        if self.membresia and self.membresia.plan:
            return self.planes.get(str(self.membresia.plan.id), self.membresia.plan)
        return self.planes.get(self.plan.value or "")

    def _actualizar_disciplinas(self):
        plan = self.plan_seleccionado
        if plan is None:
            self.ayuda_disciplinas.value = "Primero selecciona un plan."
            self.bloque_disciplinas.visible = True
        elif plan.includes_all_disciplines:
            self.bloque_disciplinas.visible = False
        else:
            self.bloque_disciplinas.visible = True
            self.ayuda_disciplinas.value = f"Este plan permite elegir {plan.discipline_limit} disciplina(s)."

    def _plan_cambiado(self, e):
        self.plan.error_text = None
        self._actualizar_disciplinas()
        self.update()

    def _sede_cambiada(self, e):
        self.sede.error_text = None
        self.update()

    def _disciplinas(self) -> list[str]:
        return [c.label for c in self.checks if c.value]

    def _validar(self, e):
        """Validación local antes de enviar; luego se pide confirmación."""
        self.plan.error_text = validators.validar_seleccion(self.plan.value, "plan")
        self.sede.error_text = validators.validar_seleccion(self.sede.value, "sede")
        plan = self.plan_seleccionado
        error_disc = None
        if plan and not plan.includes_all_disciplines:
            error_disc = validators.validar_disciplinas(self._disciplinas(), plan.discipline_limit)
        self._mostrar_error_disciplinas(error_disc)
        if self.plan.error_text or self.sede.error_text or error_disc:
            self.update()
            return
        accion = "guardar los cambios de" if self.membresia else "crear"
        self.app.page.show_dialog(
            DialogoConfirmacion(
                "Confirmar",
                f"¿Deseas {accion} esta membresía?",
                self._guardar,
                texto_confirmar="Sí, guardar",
            )
        )

    def _mostrar_error_disciplinas(self, mensaje: Optional[str]):
        self.error_disciplinas.value = mensaje or ""
        self.error_disciplinas.visible = bool(mensaje)

    async def _guardar(self):
        self.guardando.visible = True
        self.update()
        plan = self.plan_seleccionado
        disciplinas = [] if plan and plan.includes_all_disciplines else self._disciplinas()
        try:
            if self.membresia:
                cambios = {"sede_id": int(self.sede.value)}
                if plan and not plan.includes_all_disciplines:
                    cambios["disciplines"] = disciplinas
                if self.estado.visible and self.estado.value != self.membresia.status:
                    cambios["status"] = self.estado.value
                await self.app.membresias.actualizar(self.membresia.id, cambios)
                mensaje = "Membresía actualizada correctamente."
            else:
                await self.app.membresias.crear(int(self.plan.value), int(self.sede.value), disciplinas)
                mensaje = "Membresía creada. Queda pendiente hasta registrar el pago."
        except ValidacionError as exc:
            # Errores 422 de la API: se muestran en el campo correspondiente.
            errores = exc.errores_por_campo()
            self.plan.error_text = errores.get("plan_id")
            self.sede.error_text = errores.get("sede_id")
            self.estado.error_text = errores.get("status")
            self._mostrar_error_disciplinas(errores.get("disciplines"))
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
        mostrar_mensaje(self.app.page, mensaje, "exito")
        await self._on_guardado()
