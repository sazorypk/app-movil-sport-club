"""Servicio del dashboard: resumen de indicadores y series para los gráficos."""

from collections import defaultdict
from datetime import date

import config
from models import Membership, Payment
from services.api_client import ApiClient


def ultimos_meses(cantidad: int = config.MESES_GRAFICOS, hoy: date | None = None) -> list[tuple[int, int]]:
    """Devuelve [(año, mes), ...] del más antiguo al actual."""
    hoy = hoy or date.today()
    anio, mes = hoy.year, hoy.month
    meses = []
    for _ in range(cantidad):
        meses.append((anio, mes))
        mes -= 1
        if mes == 0:
            mes, anio = 12, anio - 1
    return list(reversed(meses))


MESES_CORTOS = ["Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Sep", "Oct", "Nov", "Dic"]


def etiqueta_mes(anio_mes: tuple[int, int]) -> str:
    return MESES_CORTOS[anio_mes[1] - 1]


def membresias_por_mes(membresias: list[Membership], meses: list[tuple[int, int]]) -> dict:
    """Cuenta membresías nuevas por mes y por estado."""
    conteo = {m: defaultdict(int) for m in meses}
    for membresia in membresias:
        if not membresia.created_at:
            continue
        clave = (membresia.created_at.year, membresia.created_at.month)
        if clave in conteo:
            conteo[clave]["nuevas"] += 1
            conteo[clave][membresia.status] += 1
    return conteo


def ingresos_por_mes(pagos: list[Payment], meses: list[tuple[int, int]]) -> dict:
    """Suma los pagos con estado 'paid' por mes (indicador principal)."""
    totales = {m: 0.0 for m in meses}
    for pago in pagos:
        if pago.status != "paid" or not pago.paid_at:
            continue
        clave = (pago.paid_at.year, pago.paid_at.month)
        if clave in totales:
            totales[clave] += pago.amount
    return totales


class DashboardService:
    def __init__(self, client: ApiClient):
        self.client = client

    async def resumen(self) -> dict:
        """GET /dashboard: indicadores clave según el rol del usuario."""
        return await self.client.get("/dashboard")
