"""Configuración general de la aplicación móvil Sport Club.

La URL base de la API se define solo aquí. Se puede cambiar sin tocar el código
con la variable de entorno SPORTCLUB_API_URL (por ejemplo, para apuntar a un
servidor local durante el desarrollo).
"""

import os

APP_NAME = "Sport Club"

# URL base de la API v1 en producción.
API_BASE_URL = os.getenv(
    "SPORTCLUB_API_URL", "https://sportclub.elnexusdigital.com/api/v1"
).rstrip("/")

# Nombre del dispositivo que se envía al iniciar sesión (identifica el token).
DEVICE_NAME = os.getenv("SPORTCLUB_DEVICE_NAME", "app-movil-flet")

# Tiempo máximo de espera de cada petición HTTP, en segundos.
REQUEST_TIMEOUT = 15.0

# Registros por página en los listados (la API acepta entre 1 y 50).
PAGE_SIZE = 10
MAX_PAGE_SIZE = 50

# Regla de negocio: días antes del vencimiento en que se genera la alerta.
DIAS_ALERTA_VENCIMIENTO = 7
# Regla de negocio: días que una membresía puede seguir pendiente de pago.
DIAS_MAX_PENDIENTE = 3

# Meses que se muestran en los gráficos de tendencia y comparativos.
MESES_GRAFICOS = 6

# Claves de almacenamiento local (SharedPreferences del dispositivo).
STORAGE_TOKEN_KEY = "sportclub.token"
STORAGE_THEME_KEY = "sportclub.theme"

# Disciplinas que acepta la API. La API no publica un endpoint con esta lista,
# por eso se replica aquí la constante Membership::DISCIPLINES del backend.
DISCIPLINAS = ["Fútbol", "Baloncesto", "Natación", "Atletismo", "Voleibol", "Gimnasio"]

ROL_MASTER = "master"
