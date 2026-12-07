"""Regla de negocio especial: vencimiento y pago pendiente de membresías.

Regla definida para Sport Club:
- Una membresía activa cuyo end_date ya pasó queda en estado automático "vencida".
- Una membresía activa que vence en DIAS_ALERTA_VENCIMIENTO días o menos genera
  la alerta "por vencer".
- Una membresía pendiente con más de DIAS_MAX_PENDIENTE días sin pago genera la
  alerta "pago pendiente".

Los eventos se calculan con los datos de la API (no hay base de datos local):
el historial incluye además las activaciones (pagos) y las cancelaciones.
"""

from datetime import date, timedelta
from typing import Optional

import config
from models import EventoRegla, Membership


def estado_calculado(membresia: Membership, hoy: Optional[date] = None) -> str:
    """Estado derivado: agrega 'vencida' y 'por_vencer' a los estados de la API."""
    hoy = hoy or date.today()
    if membresia.status == "active" and membresia.end_date:
        dias = (membresia.end_date - hoy).days
        if dias < 0:
            return "vencida"
        if dias <= config.DIAS_ALERTA_VENCIMIENTO:
            return "por_vencer"
    return membresia.status


def alertas_activas(membresias: list[Membership], hoy: Optional[date] = None) -> list[EventoRegla]:
    """Alertas que se cumplen hoy (se muestran como notificación)."""
    hoy = hoy or date.today()
    alertas: list[EventoRegla] = []
    for m in membresias:
        estado = estado_calculado(m, hoy)
        if estado == "vencida":
            alertas.append(EventoRegla(
                "vencida", m.end_date, m.id,
                f"La membresía #{m.id} ({m.plan_nombre}) venció el {m.end_date:%d/%m/%Y}.",
                m.socio_nombre,
            ))
        elif estado == "por_vencer":
            dias = (m.end_date - hoy).days
            texto = "hoy" if dias == 0 else f"en {dias} día(s)"
            alertas.append(EventoRegla(
                "por_vencer", m.end_date, m.id,
                f"La membresía #{m.id} ({m.plan_nombre}) vence {texto}.",
                m.socio_nombre,
            ))
        elif m.status == "pending" and m.created_at:
            creada = m.created_at.date()
            if (hoy - creada).days > config.DIAS_MAX_PENDIENTE:
                alertas.append(EventoRegla(
                    "pago_pendiente", creada + timedelta(days=config.DIAS_MAX_PENDIENTE), m.id,
                    f"La membresía #{m.id} lleva {(hoy - creada).days} días pendiente de pago.",
                    m.socio_nombre,
                ))
    return sorted(alertas, key=lambda e: e.fecha)


def historial_eventos(membresias: list[Membership], hoy: Optional[date] = None) -> list[EventoRegla]:
    """Historial completo de eventos generados por la regla, del más reciente al más antiguo."""
    hoy = hoy or date.today()
    eventos: list[EventoRegla] = list(alertas_activas(membresias, hoy))
    for m in membresias:
        for pago in m.payments:
            if pago.status == "paid" and pago.paid_at:
                eventos.append(EventoRegla(
                    "activada", pago.paid_at.date(), m.id,
                    f"Pago {pago.reference or ''} registrado: membresía #{m.id} activada.".replace("  ", " "),
                    m.socio_nombre,
                ))
        cuando = m.updated_at or m.created_at
        if m.status == "cancelled" and cuando:
            eventos.append(EventoRegla(
                "cancelada", cuando.date(), m.id,
                f"La membresía #{m.id} ({m.plan_nombre}) fue cancelada.",
                m.socio_nombre,
            ))
    return sorted(eventos, key=lambda e: e.fecha, reverse=True)
