"""Custom controls reutilizables.

Se usan dos técnicas de Flet:
- Herencia: la clase extiende un control de Flet (por ejemplo ft.Container).
- Composición: la clase arma varios controles dentro de uno solo.
"""

from __future__ import annotations

import inspect
from datetime import date, datetime
from typing import Awaitable, Callable, Optional

import flet as ft

from ui import theme


def formato_moneda(valor: float) -> str:
    return f"${valor:,.0f}".replace(",", ".")


def formato_fecha(valor: Optional[date | datetime]) -> str:
    return valor.strftime("%d/%m/%Y") if valor else "—"


async def _llamar(funcion, *args):
    resultado = funcion(*args)
    if inspect.isawaitable(resultado):
        await resultado


def cerrar_dialogo(dialogo: ft.DialogControl) -> None:
    """Cierra un dialog concreto (pop_dialog cerraría el último abierto, que puede ser un SnackBar)."""
    if dialogo.open:
        dialogo.open = False
        dialogo.update()


def mostrar_mensaje(page: ft.Page, mensaje: str, tipo: str = "info") -> None:
    """Muestra un SnackBar con el color del estado (exito, error, alerta, info)."""
    colores = {
        "exito": (theme.EXITO, ft.Icons.CHECK_CIRCLE),
        "error": (theme.ERROR, ft.Icons.ERROR),
        "alerta": (theme.ALERTA, ft.Icons.WARNING_AMBER),
        "info": (theme.INFO, ft.Icons.INFO),
    }
    color, icono = colores.get(tipo, colores["info"])
    page.show_dialog(
        ft.SnackBar(
            content=ft.Row(
                [ft.Icon(icono, color=ft.Colors.WHITE), ft.Text(mensaje, color=ft.Colors.WHITE, expand=True)]
            ),
            bgcolor=color,
            show_close_icon=True,
        )
    )


def ancho_completo(control: ft.Control) -> ft.Row:
    """Hace que un campo ocupe todo el ancho de su contenedor.

    Un TextField tiene un ancho propio de ~300 px y en pantallas anchas queda más angosto
    que los botones; dentro de una fila con expand=True se estira al ancho disponible.
    """
    control.expand = True
    return ft.Row([control])


class Tarjeta(ft.Container):
    """Tarjeta blanca con borde suave y esquinas redondeadas, como las de la web (herencia)."""

    def __init__(self, content: ft.Control, padding=16, **kwargs):
        super().__init__(
            content=content,
            padding=padding,
            border_radius=14,
            bgcolor=ft.Colors.SURFACE,
            border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
            shadow=ft.BoxShadow(blur_radius=8, spread_radius=0, offset=ft.Offset(0, 2),
                                color=ft.Colors.with_opacity(0.05, ft.Colors.BLACK)),
            **kwargs,
        )


class EstadoChip(ft.Container):
    """Etiqueta de color según el estado de una membresía, pago o alerta (herencia).

    Mismo diseño que los chips de la web: punto de color, texto en negrita y fondo suave.
    """

    def __init__(self, clave: str):
        texto, color, _ = theme.estado(clave)
        super().__init__(
            content=ft.Row(
                [
                    ft.Container(width=7, height=7, border_radius=4, bgcolor=color),
                    ft.Text(texto, size=12, color=color, weight=ft.FontWeight.W_700),
                ],
                spacing=5,
                tight=True,
                vertical_alignment=ft.CrossAxisAlignment.CENTER,
            ),
            padding=ft.Padding.symmetric(horizontal=10, vertical=4),
            border_radius=999,
            bgcolor=ft.Colors.with_opacity(0.13, color),
            border=ft.Border.all(1, ft.Colors.with_opacity(0.35, color)),
        )


class TarjetaIndicador(ft.Container):
    """Tarjeta de un indicador clave del dashboard, igual a la de la web (herencia + composición)."""

    def __init__(self, titulo: str, valor: str, icono: ft.IconData, color: str = theme.INFO, detalle: str = ""):
        super().__init__(
            content=ft.Column(
                [
                    ft.Row(
                        [
                            ft.Container(width=9, height=9, border_radius=5, bgcolor=color),
                            ft.Text(titulo, size=12, expand=True, color=ft.Colors.ON_SURFACE_VARIANT),
                            ft.Icon(icono, size=16, color=color),
                        ],
                        spacing=6,
                    ),
                    ft.Text(valor, size=22, weight=ft.FontWeight.BOLD),
                    ft.Text(detalle, size=11, color=ft.Colors.ON_SURFACE_VARIANT, visible=bool(detalle)),
                ],
                spacing=4,
            ),
            padding=14,
            border_radius=12,
            bgcolor=ft.Colors.with_opacity(0.09, color),
            border=ft.Border.all(1, ft.Colors.with_opacity(0.3, color)),
            col={"xs": 6, "md": 4, "lg": 3},
        )


class TituloSeccion(ft.Row):
    """Título de sección con la barra roja de la web."""

    def __init__(self, texto: str, icono: Optional[ft.IconData] = None, acciones: Optional[list[ft.Control]] = None):
        super().__init__(
            controls=[
                ft.Container(width=4, height=20, border_radius=2, bgcolor=theme.ROJO_MARCA),
                ft.Text(texto, size=18, weight=ft.FontWeight.BOLD, expand=True),
                *(acciones or []),
            ],
            spacing=10,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
        )


class VistaCargando(ft.Container):
    """Indicador de carga mientras se espera la respuesta de la API."""

    def __init__(self, mensaje: str = "Cargando información..."):
        super().__init__(
            content=ft.Column(
                [ft.ProgressRing(), ft.Text(mensaje, color=ft.Colors.ON_SURFACE_VARIANT)],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                tight=True,
            ),
            alignment=ft.Alignment.CENTER,
            padding=40,
            expand=True,
        )


class VistaError(ft.Container):
    """Aviso de error con botón para reintentar (sin conexión, servidor caído...)."""

    def __init__(self, mensaje: str, on_reintentar: Optional[Callable] = None, sin_conexion: bool = False):
        icono = ft.Icons.WIFI_OFF if sin_conexion else ft.Icons.ERROR_OUTLINE
        super().__init__(
            content=ft.Column(
                [
                    ft.Icon(icono, size=56, color=theme.ERROR),
                    ft.Text(mensaje, text_align=ft.TextAlign.CENTER),
                    ft.FilledButton("Reintentar", icon=ft.Icons.REFRESH, on_click=on_reintentar,
                                    visible=on_reintentar is not None),
                ],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                tight=True,
                spacing=12,
            ),
            alignment=ft.Alignment.CENTER,
            padding=30,
            expand=True,
        )


class DialogoConfirmacion(ft.AlertDialog):
    """Dialog de confirmación antes de crear, editar o eliminar registros."""

    def __init__(
        self,
        titulo: str,
        mensaje: str,
        on_confirmar: Callable[[], Awaitable[None] | None],
        texto_confirmar: str = "Confirmar",
        peligroso: bool = False,
    ):
        self._on_confirmar = on_confirmar
        color = theme.ERROR if peligroso else ft.Colors.PRIMARY
        super().__init__(
            modal=True,
            icon=ft.Icon(ft.Icons.WARNING_AMBER if peligroso else ft.Icons.HELP_OUTLINE, color=color),
            title=ft.Text(titulo),
            content=ft.Text(mensaje),
            actions=[
                ft.TextButton("Cancelar", on_click=self._cancelar),
                ft.FilledButton(texto_confirmar, on_click=self._confirmar, bgcolor=color),
            ],
            actions_alignment=ft.MainAxisAlignment.END,
        )

    def _cancelar(self, e):
        cerrar_dialogo(self)

    async def _confirmar(self, e):
        cerrar_dialogo(self)
        await _llamar(self._on_confirmar)


class CampoFecha(ft.Row):
    """Campo de fecha que solo se llena con el DatePicker de Flet (composición)."""

    def __init__(self, etiqueta: str, valor: Optional[date] = None, on_change: Optional[Callable] = None, **kwargs):
        self.valor: Optional[date] = valor
        self._on_change = on_change
        self.campo = ft.TextField(
            label=etiqueta,
            value=formato_fecha(valor) if valor else "",
            read_only=True,
            dense=True,
            expand=True,
            prefix_icon=ft.Icons.CALENDAR_MONTH,
            on_click=self._abrir,
        )
        self.selector = ft.DatePicker(
            first_date=date(2020, 1, 1),
            last_date=date(2035, 12, 31),
            help_text=etiqueta,
            cancel_text="Cancelar",
            confirm_text="Aceptar",
            on_change=self._seleccionado,
        )
        super().__init__(
            controls=[
                self.campo,
                ft.IconButton(ft.Icons.EDIT_CALENDAR, tooltip="Elegir fecha", on_click=self._abrir),
                ft.IconButton(ft.Icons.CLEAR, tooltip="Quitar fecha", on_click=self._limpiar),
            ],
            spacing=0,
            **kwargs,
        )

    def _abrir(self, e):
        self.selector.value = self.valor or date.today()
        self.page.show_dialog(self.selector)

    async def _seleccionado(self, e):
        valor = self.selector.value
        self.valor = valor.date() if isinstance(valor, datetime) else valor
        self.campo.value = formato_fecha(self.valor)
        self.campo.error = None
        self.update()
        if self._on_change:
            await _llamar(self._on_change)

    async def _limpiar(self, e):
        self.valor = None
        self.campo.value = ""
        self.update()
        if self._on_change:
            await _llamar(self._on_change)


class BarraPaginacion(ft.Row):
    """Botones anterior/siguiente para los listados paginados de la API."""

    def __init__(self, on_cambiar: Callable[[int], Awaitable[None]]):
        self._on_cambiar = on_cambiar
        self.pagina = 1
        self.ultima = 1
        self.etiqueta = ft.Text("Página 1 de 1")
        self.btn_anterior = ft.IconButton(ft.Icons.CHEVRON_LEFT, tooltip="Anterior", on_click=self._anterior)
        self.btn_siguiente = ft.IconButton(ft.Icons.CHEVRON_RIGHT, tooltip="Siguiente", on_click=self._siguiente)
        super().__init__(
            controls=[self.btn_anterior, self.etiqueta, self.btn_siguiente],
            alignment=ft.MainAxisAlignment.CENTER,
        )

    def actualizar(self, pagina: int, ultima: int, total: int) -> None:
        self.pagina, self.ultima = pagina, max(ultima, 1)
        self.etiqueta.value = f"Página {self.pagina} de {self.ultima} · {total} registros"
        self.btn_anterior.disabled = self.pagina <= 1
        self.btn_siguiente.disabled = self.pagina >= self.ultima

    async def _anterior(self, e):
        if self.pagina > 1:
            await self._on_cambiar(self.pagina - 1)

    async def _siguiente(self, e):
        if self.pagina < self.ultima:
            await self._on_cambiar(self.pagina + 1)


class Leyenda(ft.Row):
    """Leyenda de colores para los gráficos."""

    def __init__(self, items: list[tuple[str, str]]):
        super().__init__(
            controls=[
                ft.Row(
                    [ft.Container(width=12, height=12, bgcolor=color, border_radius=3), ft.Text(texto, size=12)],
                    spacing=4,
                    tight=True,
                )
                for texto, color in items
            ],
            wrap=True,
            spacing=12,
        )


class TarjetaGrafico(Tarjeta):
    """Tarjeta con título para un gráfico."""

    def __init__(self, titulo: str, icono: ft.IconData, grafico: ft.Control, leyenda: Optional[ft.Control] = None,
                 alto: int = 240, col=None):
        super().__init__(
            ft.Column(
                [
                    ft.Text(titulo, weight=ft.FontWeight.W_600),
                    ft.Container(grafico, height=alto, padding=ft.Padding.only(top=10, right=10)),
                    *([leyenda] if leyenda else []),
                ],
                spacing=6,
            ),
            padding=14,
            col=col or {"xs": 12, "md": 6},
        )
