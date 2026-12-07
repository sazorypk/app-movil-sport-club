"""Servicio de pagos simulados."""

from datetime import date
from typing import Optional

import config
from models import Page, Payment
from services.api_client import ApiClient


class PagosService:
    def __init__(self, client: ApiClient):
        self.client = client

    async def listar(
        self,
        page: int = 1,
        per_page: int = config.PAGE_SIZE,
        status: Optional[str] = None,
        desde: Optional[date] = None,
        hasta: Optional[date] = None,
    ) -> Page:
        params = {
            "page": page,
            "per_page": per_page,
            "status": status,
            "from": desde.isoformat() if desde else None,
            "to": hasta.isoformat() if hasta else None,
        }
        data = await self.client.get("/payments", params)
        return Page.from_response(data, Payment)

    async def listar_todos(self, max_paginas: int = 10, **filtros) -> list[Payment]:
        pagos: list[Payment] = []
        pagina = 1
        while pagina <= max_paginas:
            resultado = await self.listar(page=pagina, per_page=config.MAX_PAGE_SIZE, **filtros)
            pagos.extend(resultado.items)
            if pagina >= resultado.last_page:
                break
            pagina += 1
        return pagos

    async def registrar(self, membresia_id: int, metodo: str = "simulated") -> Payment:
        """Registra el pago simulado; la API activa la membresía pendiente."""
        data = await self.client.post("/payments", {"membership_id": membresia_id, "method": metodo})
        return Payment.from_dict(data.get("data", data))

    async def cambiar_estado(self, pago_id: int, estado: str) -> Payment:
        """Solo el administrador puede cambiar el estado de un pago (ej. anularlo)."""
        data = await self.client.put(f"/payments/{pago_id}", {"status": estado})
        return Payment.from_dict(data.get("data", data))
