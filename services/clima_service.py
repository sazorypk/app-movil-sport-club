"""Servicio de la API pública (Open-Meteo), consumida a través del backend propio.

La aplicación nunca llama directamente a Open-Meteo: usa el endpoint
/sedes/{id}/clima del proyecto, que tiene caché y tolerancia a fallos.
"""

from models import Clima
from services.api_client import ApiClient, ServicioNoDisponibleError


class ClimaService:
    def __init__(self, client: ApiClient):
        self.client = client

    async def clima_sede(self, sede_id: int) -> Clima:
        try:
            data = await self.client.get(f"/sedes/{sede_id}/clima")
        except ServicioNoDisponibleError as exc:
            # El backend responde 503 con available=false cuando Open-Meteo falla.
            return Clima(
                available=False,
                source="open-meteo.com",
                message=exc.mensaje,
                sede_nombre="",
                ciudad="",
            )
        return Clima.from_dict(data)
