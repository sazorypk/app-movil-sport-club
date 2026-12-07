"""Servicio de autenticación y manejo de la sesión.

El token se guarda en el almacenamiento local del dispositivo
(SharedPreferences de Flet) para que la sesión se mantenga al cerrar y volver a
abrir la aplicación, mientras el token siga siendo válido.
"""

from typing import Optional

import config
from models import User
from services.api_client import ApiClient, ApiError


class AuthService:
    def __init__(self, client: ApiClient, storage):
        self.client = client
        self.storage = storage  # ft.SharedPreferences o un objeto equivalente
        self.usuario: Optional[User] = None

    async def login(self, usuario: str, password: str) -> User:
        """Inicia sesión con el nombre de usuario, igual que en la web (o con el correo)."""
        usuario = usuario.strip()
        campo = "email" if "@" in usuario else "username"
        data = await self.client.post(
            "/login",
            {campo: usuario, "password": password, "device_name": config.DEVICE_NAME},
            notificar_401=False,
        )
        self.client.token = data["token"]
        await self.storage.set(config.STORAGE_TOKEN_KEY, data["token"])
        self.usuario = User.from_dict(data.get("user") or {})
        return self.usuario

    async def restaurar_sesion(self) -> Optional[User]:
        """Lee el token guardado y lo valida con GET /me. Devuelve None si no sirve."""
        token = await self.storage.get(config.STORAGE_TOKEN_KEY)
        if not token:
            return None
        self.client.token = str(token)
        try:
            return await self.me()
        except ApiError as exc:
            if exc.status == 401:
                await self.limpiar_sesion()
                return None
            raise

    async def me(self) -> User:
        data = await self.client.request("GET", "/me", notificar_401=False)
        self.usuario = User.from_dict(data.get("data", data))
        return self.usuario

    async def logout(self) -> None:
        """Revoca el token en el servidor y lo borra del dispositivo."""
        try:
            if self.client.token:
                await self.client.post("/logout", notificar_401=False)
        except ApiError:
            # Aunque falle la red, la sesión local se cierra igual.
            pass
        finally:
            await self.limpiar_sesion()

    async def limpiar_sesion(self) -> None:
        self.client.token = None
        self.usuario = None
        await self.storage.remove(config.STORAGE_TOKEN_KEY)
