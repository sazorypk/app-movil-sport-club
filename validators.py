"""Validaciones de datos del lado de la aplicación.

Cada función devuelve None si el valor es válido o un mensaje de error claro.
Estas validaciones no reemplazan las de la API: los errores 422 que devuelve el
servidor también se muestran en los formularios.
"""

import re
from datetime import date
from typing import Optional

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
# Letras (con tildes y ñ), números, espacios y signos básicos de puntuación.
_TEXTO_PERMITIDO_RE = re.compile(r"^[A-Za-zÁÉÍÓÚÜÑáéíóúüñ0-9\s.,;:()¿?¡!\-+/%$#&'\"]*$")
_USUARIO_RE = re.compile(r"^[A-Za-z0-9._-]+$")
_ENTERO_RE = re.compile(r"^\d+$")
_DECIMAL_RE = re.compile(r"^\d+([.,]\d{1,2})?$")


def requerido(valor: Optional[str], campo: str) -> Optional[str]:
    if valor is None or not str(valor).strip():
        return f"El campo {campo} es obligatorio."
    return None


def validar_email(valor: Optional[str]) -> Optional[str]:
    error = requerido(valor, "correo")
    if error:
        return error
    if not _EMAIL_RE.match(valor.strip()):
        return "Escribe un correo válido, por ejemplo nombre@correo.com."
    return None


def validar_usuario(valor: Optional[str]) -> Optional[str]:
    """Nombre de usuario como en la web. Si trae "@", se valida como correo."""
    error = requerido(valor, "nombre de usuario")
    if error:
        return error
    texto = valor.strip()
    if "@" in texto:
        return validar_email(texto)
    if len(texto) < 3 or len(texto) > 255:
        return "El nombre de usuario debe tener entre 3 y 255 caracteres."
    if not _USUARIO_RE.match(texto):
        return "El nombre de usuario solo puede tener letras, números, punto, guion y guion bajo."
    return None


def validar_password(valor: Optional[str]) -> Optional[str]:
    error = requerido(valor, "contraseña")
    if error:
        return error
    if len(valor) < 6:
        return "La contraseña debe tener al menos 6 caracteres."
    return None


def validar_texto(
    valor: Optional[str],
    campo: str,
    minimo: int = 3,
    maximo: int = 255,
    obligatorio: bool = True,
) -> Optional[str]:
    """Valida longitud mínima y máxima, y que no haya caracteres especiales raros."""
    texto = (valor or "").strip()
    if not texto:
        return f"El campo {campo} es obligatorio." if obligatorio else None
    if len(texto) < minimo:
        return f"El campo {campo} debe tener al menos {minimo} caracteres."
    if len(texto) > maximo:
        return f"El campo {campo} no puede tener más de {maximo} caracteres."
    if not _TEXTO_PERMITIDO_RE.match(texto):
        return f"El campo {campo} tiene caracteres no permitidos (por ejemplo < > {{ }} [ ] @ * =)."
    return None


def validar_entero(
    valor: Optional[str],
    campo: str,
    minimo: Optional[int] = None,
    maximo: Optional[int] = None,
    obligatorio: bool = True,
) -> Optional[str]:
    texto = (valor or "").strip()
    if not texto:
        return f"El campo {campo} es obligatorio." if obligatorio else None
    if not _ENTERO_RE.match(texto):
        return f"El campo {campo} solo acepta números enteros, sin letras ni símbolos."
    numero = int(texto)
    if minimo is not None and numero < minimo:
        return f"El campo {campo} debe ser mayor o igual a {minimo}."
    if maximo is not None and numero > maximo:
        return f"El campo {campo} debe ser menor o igual a {maximo}."
    return None


def validar_decimal(
    valor: Optional[str],
    campo: str,
    minimo: float = 0,
    maximo: float = 99_999_999.99,
) -> Optional[str]:
    texto = (valor or "").strip()
    if not texto:
        return f"El campo {campo} es obligatorio."
    if not _DECIMAL_RE.match(texto):
        return f"El campo {campo} solo acepta números (hasta 2 decimales), sin letras ni símbolos."
    numero = a_decimal(texto)
    if numero < minimo:
        return f"El campo {campo} debe ser mayor o igual a {minimo:g}."
    if numero > maximo:
        return f"El campo {campo} no puede superar {maximo:,.2f}."
    return None


def a_decimal(texto: str) -> float:
    return float(texto.strip().replace(",", "."))


def validar_busqueda(valor: Optional[str]) -> Optional[str]:
    return validar_texto(valor, "búsqueda", minimo=2, maximo=100, obligatorio=False)


def validar_rango_fechas(desde: Optional[date], hasta: Optional[date]) -> Optional[str]:
    if desde and hasta and desde > hasta:
        return "La fecha inicial no puede ser posterior a la fecha final."
    return None


def validar_seleccion(valor: Optional[str], campo: str) -> Optional[str]:
    if not valor:
        return f"Selecciona una opción en {campo}."
    return None


def validar_disciplinas(seleccion: list[str], limite: int) -> Optional[str]:
    if len(seleccion) != limite:
        plural = "disciplina" if limite == 1 else "disciplinas"
        return f"Selecciona exactamente {limite} {plural} para este plan."
    return None
