"""Cliente HTTP central de la aplicación.

Todas las pantallas y servicios usan esta clase para hablar con la API. Aquí se
concentran la URL base, los encabezados, el token Bearer y la traducción de los
códigos de error HTTP a excepciones de Python con mensajes claros.
"""

from __future__ import annotations

from typing import Any, Awaitable, Callable, Optional

import httpx

import config


class ApiError(Exception):
    """Error genérico devuelto por la API."""

    def __init__(self, mensaje: str, status: Optional[int] = None):
        super().__init__(mensaje)
        self.mensaje = mensaje
        self.status = status


class NoAutorizadoError(ApiError):
    """401: el token no es válido o venció. Hay que volver a iniciar sesión."""


class SinPermisoError(ApiError):
    """403: el rol del usuario no tiene permiso para la acción."""


class NoEncontradoError(ApiError):
    """404: el registro no existe."""


class ValidacionError(ApiError):
    """422: errores de validación, con el detalle de cada campo."""

    def __init__(self, mensaje: str, errores: dict[str, list[str]]):
        super().__init__(mensaje, 422)
        self.errores = errores

    def errores_por_campo(self) -> dict[str, str]:
        """Agrupa 'disciplines.0' en 'disciplines' y deja el primer mensaje."""
        resultado: dict[str, str] = {}
        for campo, mensajes in self.errores.items():
            base = campo.split(".")[0]
            if base not in resultado and mensajes:
                resultado[base] = mensajes[0]
        return resultado


class DemasiadasPeticionesError(ApiError):
    """429: se superó el límite de peticiones (por ejemplo, intentos de login)."""


class ServicioNoDisponibleError(ApiError):
    """503 u otros 5xx: el servidor o un servicio externo no está disponible."""


class SinConexionError(ApiError):
    """No hubo respuesta: sin internet, DNS caído o servidor apagado."""


class ApiClient:
    def __init__(
        self,
        base_url: str = config.API_BASE_URL,
        timeout: float = config.REQUEST_TIMEOUT,
        transport: Optional[httpx.AsyncBaseTransport] = None,
    ):
        self.base_url = base_url.rstrip("/")
        self.token: Optional[str] = None
        # Se llama cuando la API responde 401, para llevar al usuario al login.
        self.on_unauthorized: Optional[Callable[[], Awaitable[None]]] = None
        self._client = httpx.AsyncClient(
            base_url=self.base_url,
            timeout=timeout,
            transport=transport,
            follow_redirects=True,
        )

    def _headers(self) -> dict[str, str]:
        headers = {"Accept": "application/json", "Content-Type": "application/json"}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        return headers

    @staticmethod
    def _limpiar_params(params: Optional[dict]) -> Optional[dict]:
        if not params:
            return None
        return {k: v for k, v in params.items() if v not in (None, "")}

    async def request(
        self,
        method: str,
        path: str,
        params: Optional[dict] = None,
        json: Optional[dict] = None,
        notificar_401: bool = True,
    ) -> Any:
        try:
            response = await self._client.request(
                method,
                path if path.startswith("/") else f"/{path}",
                params=self._limpiar_params(params),
                json=json,
                headers=self._headers(),
            )
        except httpx.TimeoutException as exc:
            raise SinConexionError(
                "El servidor tardó demasiado en responder. Revisa tu conexión e intenta de nuevo."
            ) from exc
        except httpx.HTTPError as exc:
            raise SinConexionError(
                "No hay conexión con el servidor. Revisa tu internet e intenta de nuevo."
            ) from exc

        return await self._procesar(response, notificar_401)

    async def _procesar(self, response: httpx.Response, notificar_401: bool) -> Any:
        try:
            data = response.json() if response.content else {}
        except ValueError:
            data = {}
        mensaje = data.get("message") if isinstance(data, dict) else None
        status = response.status_code

        if 200 <= status < 300:
            return data
        if status == 401:
            if notificar_401 and self.on_unauthorized:
                await self.on_unauthorized()
            raise NoAutorizadoError("Tu sesión venció o no es válida. Inicia sesión de nuevo.", 401)
        if status == 403:
            raise SinPermisoError(
                mensaje if mensaje and mensaje != "This action is unauthorized."
                else "Tu rol no tiene permiso para realizar esta acción.",
                403,
            )
        if status == 404:
            raise NoEncontradoError("El registro no existe o fue eliminado.", 404)
        if status == 422:
            errores = data.get("errors") if isinstance(data, dict) else None
            if errores:
                return_msg = mensaje or "Revisa los datos del formulario."
                raise ValidacionError(return_msg, errores)
            # Algunos endpoints devuelven 422 solo con un mensaje (ej. eliminar plan con membresías).
            raise ValidacionError(mensaje or "No se pudo procesar la solicitud.", {})
        if status == 429:
            raise DemasiadasPeticionesError(
                "Hiciste demasiados intentos. Espera un minuto e intenta otra vez.", 429
            )
        if status >= 500:
            raise ServicioNoDisponibleError(
                mensaje or "El servidor no está disponible en este momento. Intenta más tarde.", status
            )
        raise ApiError(mensaje or f"Error inesperado del servidor ({status}).", status)

    async def get(self, path: str, params: Optional[dict] = None) -> Any:
        return await self.request("GET", path, params=params)

    async def post(self, path: str, json: Optional[dict] = None, **kwargs) -> Any:
        return await self.request("POST", path, json=json, **kwargs)

    async def put(self, path: str, json: Optional[dict] = None) -> Any:
        return await self.request("PUT", path, json=json)

    async def patch(self, path: str, json: Optional[dict] = None) -> Any:
        return await self.request("PATCH", path, json=json)

    async def delete(self, path: str) -> Any:
        return await self.request("DELETE", path)

    async def close(self) -> None:
        await self._client.aclose()
