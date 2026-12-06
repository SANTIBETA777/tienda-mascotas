"""Validación local de los formularios."""

import re
from collections.abc import Collection, Mapping
from datetime import date
from decimal import Decimal
from unicodedata import category

MAX_PRECIO = Decimal("9999999999.99")
MAX_STOCK = 4294967295


def _has_control_characters(value: str, *, multiline: bool = False) -> bool:
    allowed = "\n\r\t" if multiline else ""
    return any(category(character) == "Cc" and character not in allowed for character in value)


def validate_login(email: str, password: str) -> dict[str, str]:
    errors = {}
    invalid_email = _has_control_characters(email)
    email = email.strip()
    if invalid_email:
        errors["email"] = "El correo electrónico contiene caracteres de control."
    elif not email:
        errors["email"] = "Ingresa tu correo electrónico."
    elif len(email) > 191 or not re.fullmatch(r"[^@\s]+@[^@\s]+", email):
        errors["email"] = "Ingresa un correo válido de hasta 191 caracteres."

    if not password.strip(" \t\n\r\v"):
        errors["password"] = "Ingresa tu contraseña."
    elif "\x00" in password or len(password.encode("utf-8")) > 72:
        errors["password"] = "La contraseña admite hasta 72 bytes y no admite bytes nulos."
    return errors


def validate_producto(
    values: Mapping[str, str | None], categorias: Collection[int], *, editar: bool = False
) -> tuple[dict[str, str | int], dict[str, str]]:
    payload = {}
    errors = {}
    for campo, maximo, label in (("nombre", 150, "nombre"), ("marca", 100, "marca")):
        raw_value = values.get(campo) or ""
        value = raw_value.strip()
        if _has_control_characters(raw_value):
            errors[campo] = f"El campo {campo} contiene caracteres de control."
        elif not 1 <= len(value) <= maximo:
            errors[campo] = f"Ingresa {label} de 1 a {maximo} caracteres."
        else:
            payload[campo] = value

    precio = (values.get("precio") or "").strip()
    if re.fullmatch(r"\+?(?:[0-9]+(?:\.[0-9]{0,2})?|\.[0-9]{1,2})", precio) and Decimal(precio) <= MAX_PRECIO:
        payload["precio"] = format(Decimal(precio), ".2f")
    else:
        errors["precio"] = "Ingresa un precio entre 0 y 9999999999.99, con hasta dos decimales."

    stock = (values.get("stock") or "").strip()
    if stock or editar:
        digits = stock.lstrip("0") or "0"
        if re.fullmatch(r"[0-9]+", stock) and len(digits) <= 10 and int(digits) <= MAX_STOCK:
            payload["stock"] = int(digits)
        else:
            errors["stock"] = "Ingresa existencias enteras entre 0 y 4294967295."

    categoria = next((identifier for identifier in categorias if str(identifier) == values.get("categoria_id")), None)
    if categoria is None:
        errors["categoria_id"] = "Selecciona una categoría disponible."
    else:
        payload["categoria_id"] = categoria

    return payload, errors


def validate_categoria(values: Mapping[str, str | None]) -> tuple[dict[str, str | None], dict[str, str]]:
    payload = {}
    errors = {}
    for field, maximum, label in (
        ("nombre", 150, "el nombre"), ("tipo_mascota", 100, "el tipo de mascota"),
    ):
        raw_value = values.get(field) or ""
        value = raw_value.strip()
        if _has_control_characters(raw_value):
            errors[field] = f"El campo {field.replace('_', ' ')} contiene caracteres de control."
        elif not 1 <= len(value) <= maximum:
            errors[field] = f"Ingresa {label} con 1 a {maximum} caracteres."
        else:
            payload[field] = value

    raw_description = values.get("descripcion") or ""
    descripcion = raw_description.strip()
    if _has_control_characters(raw_description, multiline=True):
        errors["descripcion"] = "La descripción contiene caracteres de control."
    elif len(descripcion.encode("utf-8")) > 65535:
        errors["descripcion"] = "La descripción admite hasta 65535 bytes en UTF-8."
    else:
        payload["descripcion"] = descripcion or None
    return payload, errors


def _entero_inventario(value: str | None, minimum: int) -> int | None:
    text = (value or "").strip()
    digits = text.lstrip("0") or "0"
    if re.fullmatch(r"[0-9]+", text) and len(digits) <= 10:
        number = int(digits)
        if minimum <= number <= MAX_STOCK:
            return number
    return None


def validate_stock(value: str | None) -> tuple[int | None, dict[str, str]]:
    stock = _entero_inventario(value, 0)
    return stock, {"stock": f"Ingresa existencias enteras entre 0 y {MAX_STOCK}."} if stock is None else {}


def validate_movimiento(
    values: Mapping[str, str | None], productos: Collection[int],
) -> tuple[dict[str, str | int], dict[str, str]]:
    payload = {}
    errors = {}
    producto = next((identifier for identifier in productos if str(identifier) == values.get("producto_id")), None)
    if producto is None:
        errors["producto_id"] = "Selecciona un producto disponible."
    else:
        payload["producto_id"] = producto

    tipo = values.get("tipo")
    if tipo in ("entrada", "salida"):
        payload["tipo"] = tipo
    else:
        errors["tipo"] = "Selecciona Entrada o Salida."

    cantidad = _entero_inventario(values.get("cantidad"), 1)
    if cantidad is None:
        errors["cantidad"] = f"Ingresa una cantidad entera entre 1 y {MAX_STOCK}."
    else:
        payload["cantidad"] = cantidad

    raw_reason = values.get("motivo") or ""
    motivo = raw_reason.strip()
    if _has_control_characters(raw_reason, multiline=True):
        errors["motivo"] = "El motivo contiene caracteres de control."
    elif not 1 <= len(motivo) <= 255:
        errors["motivo"] = "Ingresa un motivo de 1 a 255 caracteres."
    else:
        payload["motivo"] = motivo

    return payload, errors


def validate_rango_fechas(desde: date | None, hasta: date | None) -> dict[str, str]:
    if desde is not None and hasta is not None and desde > hasta:
        return {"hasta": "La fecha final debe ser igual o posterior a la inicial."}
    return {}
