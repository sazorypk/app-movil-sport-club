"""Servicio de sedes del club."""

import config
from models import Page, Sede
from services.api_client import ApiClient


class SedesService:
    def __init__(self, client: ApiClient):
        self.client = client

    async def listar_todas(self, solo_activas: bool = True) -> list[Sede]:
        sedes: list[Sede] = []
        pagina = 1
        while True:
            params = {"page": pagina, "per_page": config.MAX_PAGE_SIZE}
            if solo_activas:
                params["is_active"] = 1
            data = await self.client.get("/sedes", params)
            resultado = Page.from_response(data, Sede)
            sedes.extend(resultado.items)
            if pagina >= resultado.last_page:
                return sedes
            pagina += 1
