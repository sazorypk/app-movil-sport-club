"""Servicio de membresías (entidad principal)."""

from datetime import date
from typing import Optional

import config
from models import Membership, Page
from services.api_client import ApiClient


class MembresiasService:
    def __init__(self, client: ApiClient):
        self.client = client

    async def listar(
        self,
        page: int = 1,
        per_page: int = config.PAGE_SIZE,
        status: Optional[str] = None,
        plan_id: Optional[int] = None,
        sede_id: Optional[int] = None,
        desde: Optional[date] = None,
        hasta: Optional[date] = None,
        search: Optional[str] = None,
    ) -> Page:
        params = {
            "page": page,
            "per_page": per_page,
            "status": status,
            "plan_id": plan_id,
            "sede_id": sede_id,
            "from": desde.isoformat() if desde else None,
            "to": hasta.isoformat() if hasta else None,
            "search": search,
        }
        data = await self.client.get("/memberships", params)
        return Page.from_response(data, Membership)

    async def listar_todas(self, max_paginas: int = 10, **filtros) -> list[Membership]:
        """Trae varias páginas para calcular gráficos y alertas."""
        membresias: list[Membership] = []
        pagina = 1
        while pagina <= max_paginas:
            resultado = await self.listar(page=pagina, per_page=config.MAX_PAGE_SIZE, **filtros)
            membresias.extend(resultado.items)
            if pagina >= resultado.last_page:
                break
            pagina += 1
        return membresias

    async def crear(self, plan_id: int, sede_id: int, disciplinas: list[str]) -> Membership:
        payload = {"plan_id": plan_id, "sede_id": sede_id, "disciplines": disciplinas}
        data = await self.client.post("/memberships", payload)
        return Membership.from_dict(data.get("data", data))

    async def actualizar(self, membresia_id: int, cambios: dict) -> Membership:
        data = await self.client.put(f"/memberships/{membresia_id}", cambios)
        return Membership.from_dict(data.get("data", data))

    async def eliminar(self, membresia_id: int) -> str:
        data = await self.client.delete(f"/memberships/{membresia_id}")
        return data.get("message", "Membresía eliminada correctamente.")
