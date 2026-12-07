"""Pruebas de la lógica sin interfaz: validaciones, cliente HTTP y regla de negocio.

Ejecutar con:  python -m pytest -q
"""

import asyncio
import json
from datetime import date, datetime, timedelta

import httpx
import pytest

import validators
from models import Membership, Payment
from services import alertas_service
from services.api_client import (
    ApiClient,
    NoAutorizadoError,
    SinConexionError,
    SinPermisoError,
    ValidacionError,
)
from services.auth_service import AuthService
from services.dashboard_service import ingresos_por_mes, membresias_por_mes, ultimos_meses
from services.membresias_service import MembresiasService


class MemoriaStorage:
    def __init__(self):
        self.datos = {}

    async def set(self, k, v):
        self.datos[k] = v
        return True

    async def get(self, k):
        return self.datos.get(k)

    async def remove(self, k):
        self.datos.pop(k, None)
        return True


def cliente(handler):
    return ApiClient(base_url="https://api.test/api/v1", transport=httpx.MockTransport(handler))


def run(coro):
    return asyncio.run(coro)


# ----------------------------------------------------------------- validadores
def test_validar_entero_rechaza_letras():
    assert "solo acepta números" in validators.validar_entero("12a", "edad")
    assert validators.validar_entero("12", "edad") is None


def test_validar_decimal():
    assert validators.validar_decimal("80000", "precio") is None
    assert validators.validar_decimal("80.000,5", "precio") is not None
    assert validators.validar_decimal("abc", "precio") is not None
    assert validators.validar_decimal("12,50", "precio") is None


def test_validar_texto_longitud_y_caracteres():
    assert "al menos 3" in validators.validar_texto("ab", "nombre")
    assert "más de 5" in validators.validar_texto("abcdefg", "nombre", maximo=5)
    assert "no permitidos" in validators.validar_texto("Plan <script>", "nombre")
    assert validators.validar_texto("Plan Fútbol Básico", "nombre") is None


def test_validar_email_y_fechas():
    assert validators.validar_email("malo") is not None
    assert validators.validar_email("a@b.co") is None
    assert validators.validar_rango_fechas(date(2026, 5, 2), date(2026, 5, 1)) is not None


# --------------------------------------------------------------- cliente HTTP
def test_envia_token_bearer_y_filtros():
    visto = {}

    def handler(request):
        visto["auth"] = request.headers.get("Authorization")
        visto["params"] = dict(request.url.params)
        return httpx.Response(200, json={"data": [], "meta": {"current_page": 1, "last_page": 1, "total": 0}})

    c = cliente(handler)
    c.token = "abc"
    run(MembresiasService(c).listar(status="active", desde=date(2026, 1, 1), search=None))
    assert visto["auth"] == "Bearer abc"
    assert visto["params"]["status"] == "active"
    assert visto["params"]["from"] == "2026-01-01"
    assert "search" not in visto["params"]


def test_errores_http():
    respuestas = {
        "/api/v1/a": httpx.Response(401, json={"message": "Unauthenticated."}),
        "/api/v1/b": httpx.Response(403, json={"message": "This action is unauthorized."}),
        "/api/v1/c": httpx.Response(422, json={"message": "x", "errors": {"disciplines.0": ["Mal"], "plan_id": ["Req"]}}),
    }
    llamado = []

    async def on_401():
        llamado.append(True)

    c = cliente(lambda r: respuestas[r.url.path])
    c.on_unauthorized = on_401
    with pytest.raises(NoAutorizadoError):
        run(c.get("/a"))
    assert llamado
    with pytest.raises(SinPermisoError):
        run(c.get("/b"))
    with pytest.raises(ValidacionError) as exc:
        run(c.get("/c"))
    assert exc.value.errores_por_campo() == {"disciplines": "Mal", "plan_id": "Req"}


def test_sin_conexion():
    def handler(request):
        raise httpx.ConnectError("caído")

    with pytest.raises(SinConexionError):
        run(cliente(handler).get("/me"))


def test_validar_usuario():
    assert validators.validar_usuario("") is not None
    assert validators.validar_usuario("ab") is not None
    assert validators.validar_usuario("socio movil") is not None
    assert validators.validar_usuario("socio.movil_1-a") is None
    assert validators.validar_usuario("socio@club.co") is None
    assert validators.validar_usuario("socio@") is not None


def test_login_envia_username_o_email():
    enviados = []

    def handler(request):
        enviados.append(json.loads(request.content))
        return httpx.Response(200, json={"token": "1|t", "user": {"id": 1, "name": "Ana", "role": "member"}})

    auth = AuthService(cliente(handler), MemoriaStorage())
    run(auth.login("  socio.movil ", "secreto"))
    run(auth.login("ana@club.co", "secreto"))
    assert enviados[0]["username"] == "socio.movil" and "email" not in enviados[0]
    assert enviados[1]["email"] == "ana@club.co" and "username" not in enviados[1]


def test_login_guarda_token_y_logout_lo_borra():
    def handler(request):
        if request.url.path.endswith("/login"):
            body = json.loads(request.content)
            assert body["device_name"]
            return httpx.Response(200, json={"token": "1|t", "user": {"id": 1, "name": "Ana", "email": "a@b.co", "role": "master"}})
        return httpx.Response(200, json={"message": "ok"})

    storage = MemoriaStorage()
    auth = AuthService(cliente(handler), storage)
    usuario = run(auth.login("a@b.co", "secreto"))
    assert usuario.es_master and storage.datos
    run(auth.logout())
    assert not storage.datos and auth.client.token is None


# ---------------------------------------------------------- regla de negocio
def _m(id, status, end=None, created=None, pagos=None):
    return Membership(id=id, status=status, price_at_signup=80000, end_date=end,
                      created_at=created, payments=pagos or [])


def test_regla_vencimiento():
    hoy = date(2026, 12, 7)
    ms = [
        _m(1, "active", hoy + timedelta(days=3)),
        _m(2, "active", hoy - timedelta(days=1)),
        _m(3, "active", hoy + timedelta(days=30)),
        _m(4, "pending", created=datetime(2026, 11, 20)),
    ]
    assert alertas_service.estado_calculado(ms[0], hoy) == "por_vencer"
    assert alertas_service.estado_calculado(ms[1], hoy) == "vencida"
    assert alertas_service.estado_calculado(ms[2], hoy) == "active"
    tipos = sorted(a.tipo for a in alertas_service.alertas_activas(ms, hoy))
    assert tipos == ["pago_pendiente", "por_vencer", "vencida"]


def test_series_graficos():
    meses = ultimos_meses(3, date(2026, 1, 15))
    assert meses == [(2025, 11), (2025, 12), (2026, 1)]
    ms = [_m(1, "active", created=datetime(2026, 1, 3)), _m(2, "cancelled", created=datetime(2025, 12, 3))]
    conteo = membresias_por_mes(ms, meses)
    assert conteo[(2026, 1)]["nuevas"] == 1 and conteo[(2025, 12)]["cancelled"] == 1
    pagos = [Payment(1, 1, 50000, "paid", paid_at=datetime(2026, 1, 4)),
             Payment(2, 1, 9999, "voided", paid_at=datetime(2026, 1, 4))]
    assert ingresos_por_mes(pagos, meses)[(2026, 1)] == 50000
