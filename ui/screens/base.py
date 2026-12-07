"""Clase base de las pantallas (la "V" del MVC).

Centraliza el indicador de carga y el manejo de errores de la API para que todas
las pantallas se comporten igual ante 401, 403, 422 o falta de conexión.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Awaitable, Callable, Optional

import flet as ft

from services.api_client import (
    ApiError,
    NoAutorizadoError,
    ServicioNoDisponibleError,
    SinConexionError,
    SinPermisoError,
    ValidacionError,
)
from ui.components import VistaCargando, VistaError, mostrar_mensaje

if TYPE_CHECKING:
    from main import SportClubApp


class PantallaBase(ft.Container):
    titulo = "Pantalla"
    icono = ft.Icons.APPS

    def __init__(self, app: "SportClubApp"):
        super().__init__(expand=True, padding=16)
        self.app = app
        self.content = VistaCargando()

    @property
    def usuario(self):
        return self.app.usuario

    @property
    def es_master(self) -> bool:
        return bool(self.usuario and self.usuario.es_master)

    async def cargar(self) -> None:
        """Cada pantalla pide aquí sus datos a la API."""

    def mostrar_cargando(self, mensaje: str = "Cargando información...") -> None:
        self.content = VistaCargando(mensaje)
        self.update()

    async def ejecutar(
        self,
        accion: Callable[[], Awaitable[None]],
        reintentar: Optional[Callable] = None,
        en_pantalla: bool = True,
    ) -> bool:
        """Ejecuta una llamada a la API y traduce los errores a avisos claros.

        Devuelve True si la acción terminó sin errores.
        """
        try:
            await accion()
            return True
        except NoAutorizadoError:
            # El cliente HTTP ya llevó al usuario a la pantalla de inicio de sesión.
            return False
        except SinPermisoError as exc:
            mostrar_mensaje(self.app.page, exc.mensaje, "alerta")
        except (SinConexionError, ServicioNoDisponibleError) as exc:
            if en_pantalla:
                self.content = VistaError(exc.mensaje, reintentar or self._recargar,
                                          sin_conexion=isinstance(exc, SinConexionError))
                self.update()
            else:
                mostrar_mensaje(self.app.page, exc.mensaje, "error")
        except ValidacionError as exc:
            detalle = "; ".join(exc.errores_por_campo().values())
            mostrar_mensaje(self.app.page, detalle or exc.mensaje, "error")
        except ApiError as exc:
            if en_pantalla:
                self.content = VistaError(exc.mensaje, reintentar or self._recargar)
                self.update()
            else:
                mostrar_mensaje(self.app.page, exc.mensaje, "error")
        return False

    async def _recargar(self, e=None):
        self.mostrar_cargando()
        await self.cargar()
