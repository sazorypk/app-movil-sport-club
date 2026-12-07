"""Servicio de planes (entidad de clasificación)."""

from typing import Optional

import config
from models import Page, Plan
from services.api_client import ApiClient


class PlanesService:
    def __init__(self, client: ApiClient):
        self.client = client

    async def listar(
        self,
        page: int = 1,
        per_page: int = config.PAGE_SIZE,
        search: Optional[str] = None,
        is_active: Optional[bool] = None,
    ) -> Page:
        params = {"page": page, "per_page": per_page, "search": search}
        if is_active is not None:
            params["is_active"] = 1 if is_active else 0
        data = await self.client.get("/plans", params)
        return Page.from_response(data, Plan)

    async def listar_todos(self, solo_activos: bool = False) -> list[Plan]:
        """Recorre todas las páginas; se usa para Dropdowns y gráficos."""
        planes: list[Plan] = []
        pagina = 1
        while True:
            resultado = await self.listar(
                page=pagina,
                per_page=config.MAX_PAGE_SIZE,
                is_active=True if solo_activos else None,
            )
            planes.extend(resultado.items)
            if pagina >= resultado.last_page:
                return planes
            pagina += 1

    async def crear(self, plan: Plan) -> Plan:
        data = await self.client.post("/plans", plan.to_payload())
        return Plan.from_dict(data.get("data", data))

    async def actualizar(self, plan: Plan) -> Plan:
        data = await self.client.put(f"/plans/{plan.id}", plan.to_payload())
        return Plan.from_dict(data.get("data", data))

    async def eliminar(self, plan_id: int) -> str:
        data = await self.client.delete(f"/plans/{plan_id}")
        return data.get("message", "Plan eliminado correctamente.")
