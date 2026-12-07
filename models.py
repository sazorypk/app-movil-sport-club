"""Modelos de datos (la "M" del patrón MVC).

Cada clase convierte el JSON de la API en un objeto de Python con tipos claros.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any, Optional


def _parse_date(value: Any) -> Optional[date]:
    if not value:
        return None
    try:
        return date.fromisoformat(str(value)[:10])
    except ValueError:
        return None


def _parse_datetime(value: Any) -> Optional[datetime]:
    if not value:
        return None
    try:
        return datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return None


@dataclass
class User:
    id: int
    name: str
    email: str
    role: str
    username: Optional[str] = None

    @property
    def es_master(self) -> bool:
        return self.role == "master"

    @property
    def rol_legible(self) -> str:
        return "Administrador" if self.es_master else "Miembro"

    @classmethod
    def from_dict(cls, data: dict) -> "User":
        return cls(
            id=data.get("id", 0),
            name=data.get("name") or "",
            email=data.get("email") or "",
            role=data.get("role") or "member",
            username=data.get("username"),
        )


@dataclass
class Plan:
    """Entidad de clasificación: cada membresía pertenece a un plan."""

    id: int
    name: str
    price: float
    description: str = ""
    is_active: bool = True
    includes_all_disciplines: bool = False
    discipline_limit: int = 1
    memberships_count: Optional[int] = None

    @classmethod
    def from_dict(cls, data: dict) -> "Plan":
        return cls(
            id=data.get("id", 0),
            name=data.get("name") or "",
            price=float(data.get("price") or 0),
            description=data.get("description") or "",
            is_active=bool(data.get("is_active", True)),
            includes_all_disciplines=bool(data.get("includes_all_disciplines", False)),
            discipline_limit=int(data.get("discipline_limit") or 1),
            memberships_count=data.get("memberships_count"),
        )

    def to_payload(self) -> dict:
        return {
            "name": self.name,
            "description": self.description or None,
            "price": self.price,
            "is_active": self.is_active,
            "includes_all_disciplines": self.includes_all_disciplines,
            "discipline_limit": self.discipline_limit,
        }


@dataclass
class Sede:
    id: int
    name: str
    address: str = ""
    is_active: bool = True

    @classmethod
    def from_dict(cls, data: dict) -> "Sede":
        return cls(
            id=data.get("id", 0),
            name=data.get("name") or "",
            address=data.get("address") or "",
            is_active=bool(data.get("is_active", True)),
        )


@dataclass
class Payment:
    id: int
    membership_id: int
    amount: float
    status: str
    method: str = "simulated"
    reference: str = ""
    paid_at: Optional[datetime] = None

    @classmethod
    def from_dict(cls, data: dict) -> "Payment":
        return cls(
            id=data.get("id", 0),
            membership_id=data.get("membership_id", 0),
            amount=float(data.get("amount") or 0),
            status=data.get("status") or "",
            method=data.get("method") or "simulated",
            reference=data.get("reference") or "",
            paid_at=_parse_datetime(data.get("paid_at")),
        )


@dataclass
class Membership:
    """Entidad principal del proyecto."""

    id: int
    status: str
    price_at_signup: float
    disciplines: list[str] = field(default_factory=list)
    start_date: Optional[date] = None
    end_date: Optional[date] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    user: Optional[User] = None
    plan: Optional[Plan] = None
    sede: Optional[Sede] = None
    payments: list[Payment] = field(default_factory=list)

    @property
    def plan_nombre(self) -> str:
        return self.plan.name if self.plan else "Sin plan"

    @property
    def sede_nombre(self) -> str:
        return self.sede.name if self.sede else "Sin sede"

    @property
    def socio_nombre(self) -> str:
        return self.user.name if self.user else "Yo"

    def dias_para_vencer(self, hoy: Optional[date] = None) -> Optional[int]:
        if not self.end_date:
            return None
        return (self.end_date - (hoy or date.today())).days

    @classmethod
    def from_dict(cls, data: dict) -> "Membership":
        user = data.get("user")
        plan = data.get("plan")
        sede = data.get("sede")
        return cls(
            id=data.get("id", 0),
            status=data.get("status") or "pending",
            price_at_signup=float(data.get("price_at_signup") or 0),
            disciplines=list(data.get("disciplines") or []),
            start_date=_parse_date(data.get("start_date")),
            end_date=_parse_date(data.get("end_date")),
            created_at=_parse_datetime(data.get("created_at")),
            updated_at=_parse_datetime(data.get("updated_at")),
            user=User.from_dict(user) if isinstance(user, dict) else None,
            plan=Plan.from_dict(plan) if isinstance(plan, dict) else None,
            sede=Sede.from_dict(sede) if isinstance(sede, dict) else None,
            payments=[Payment.from_dict(p) for p in data.get("payments") or [] if isinstance(p, dict)],
        )


@dataclass
class Page:
    """Resultado paginado que devuelve Laravel (data + meta)."""

    items: list
    current_page: int = 1
    last_page: int = 1
    total: int = 0

    @classmethod
    def from_response(cls, data: dict, model) -> "Page":
        meta = data.get("meta") or {}
        items = [model.from_dict(item) for item in data.get("data") or []]
        return cls(
            items=items,
            current_page=int(meta.get("current_page") or 1),
            last_page=int(meta.get("last_page") or 1),
            total=int(meta.get("total") or len(items)),
        )


@dataclass
class Clima:
    """Información de la API pública Open-Meteo, entregada por el backend."""

    available: bool
    source: str
    message: Optional[str]
    sede_nombre: str
    ciudad: str
    temperatura: Optional[float] = None
    humedad: Optional[float] = None
    precipitacion: Optional[float] = None
    viento: Optional[float] = None
    apto_aire_libre: Optional[bool] = None
    hora: Optional[str] = None

    @classmethod
    def from_dict(cls, data: dict) -> "Clima":
        sede = data.get("sede") or {}
        weather = data.get("weather") or {}
        return cls(
            available=bool(data.get("available")),
            source=data.get("source") or "",
            message=data.get("message"),
            sede_nombre=sede.get("name") or "",
            ciudad=sede.get("city") or "",
            temperatura=weather.get("temperature_c"),
            humedad=weather.get("humidity_percent"),
            precipitacion=weather.get("precipitation_mm"),
            viento=weather.get("wind_speed_kmh"),
            apto_aire_libre=weather.get("outdoor_suitable"),
            hora=weather.get("time"),
        )


@dataclass
class EventoRegla:
    """Evento generado por la regla de negocio de vencimiento de membresías."""

    tipo: str  # vencida, por_vencer, pago_pendiente, activada, cancelada
    fecha: date
    membresia_id: int
    descripcion: str
    socio: str = ""
