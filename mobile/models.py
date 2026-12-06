"""Datos de sesión y del catálogo de Tienda de Mascotas."""

import re
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal
from typing import Literal


type Role = Literal["administrador", "empleado"]
type TipoMovimiento = Literal["entrada", "salida"]


@dataclass(frozen=True)
class User:
    id: int
    name: str
    email: str
    role: Role


@dataclass(frozen=True)
class Categoria:
    id: int
    nombre: str
    tipo_mascota: str
    descripcion: str | None = None

    @classmethod
    def from_json(cls, value: object) -> "Categoria":
        match value:
            case {
                "id": int(identifier), "nombre": str(nombre), "tipo_mascota": str(tipo),
                "descripcion": descripcion,
            } if type(identifier) is int and identifier > 0:
                if descripcion is None or isinstance(descripcion, str):
                    return cls(identifier, nombre, tipo, descripcion)
        raise ValueError("Categoría inválida.")


@dataclass(frozen=True)
class Producto:
    id: int
    nombre: str
    marca: str
    precio: Decimal
    stock: int
    categoria_id: int
    categoria: Categoria | None

    @classmethod
    def from_json(cls, value: object) -> "Producto":
        match value:
            case {
                "id": int(identifier), "nombre": str(nombre), "marca": str(marca),
                "precio": str(precio), "stock": int(stock), "categoria_id": int(categoria_id),
            }:
                if (
                    type(identifier) is int and identifier > 0
                    and type(stock) is int and 0 <= stock <= 4294967295
                    and type(categoria_id) is int and categoria_id > 0
                    and re.fullmatch(r"[0-9]{1,10}\.[0-9]{2}", precio)
                ):
                    raw_categoria = value.get("categoria")
                    categoria = None if raw_categoria is None else Categoria.from_json(raw_categoria)
                    if categoria is None or categoria.id == categoria_id:
                        return cls(identifier, nombre, marca, Decimal(precio), stock, categoria_id, categoria)
        raise ValueError("Producto inválido.")


@dataclass(frozen=True)
class ResponsableMovimiento:
    id: int
    name: str


@dataclass(frozen=True)
class Movimiento:
    id: int
    producto_id: int | None
    producto_nombre: str
    tipo: TipoMovimiento
    cantidad: int
    motivo: str
    usuario_id: int
    usuario: ResponsableMovimiento | None
    created_at: datetime | None
    updated_at: datetime | None

    @classmethod
    def from_json(cls, value: object) -> "Movimiento":
        match value:
            case {
                "id": identifier, "producto_id": producto_id, "producto_nombre": str(nombre),
                "tipo": tipo, "cantidad": cantidad, "motivo": str(motivo),
                "usuario_id": usuario_id, "created_at": created_at, "updated_at": updated_at,
            } if (
                all(type(number) is int and number > 0 for number in (identifier, cantidad, usuario_id))
                and cantidad <= 4294967295
                and (producto_id is None or (type(producto_id) is int and producto_id > 0))
                and tipo in ("entrada", "salida")
            ):
                usuario = None
                if "usuario" in value:
                    match value["usuario"]:
                        case {"id": int(uid), "name": str(name)} if type(uid) is int and uid == usuario_id:
                            usuario = ResponsableMovimiento(uid, name)
                        case _:
                            raise ValueError("Responsable inválido.")
                return cls(
                    identifier, producto_id, nombre, tipo, cantidad, motivo, usuario_id, usuario,
                    cls._fecha(created_at), cls._fecha(updated_at),
                )
        raise ValueError("Movimiento inválido.")

    @staticmethod
    def _fecha(value: object) -> datetime | None:
        if value is None:
            return None
        if isinstance(value, str):
            fecha = datetime.fromisoformat(value)
            if fecha.utcoffset() is not None:
                return fecha
        raise ValueError("Fecha de movimiento inválida.")

    @property
    def responsable(self) -> str:
        return self.usuario.name if self.usuario is not None else f"Usuario #{self.usuario_id}"


@dataclass(frozen=True)
class ResumenInventario:
    total_categorias: int
    total_productos: int
    productos_disponibles: int
    productos_agotados: int
    total_unidades: int
    valor_total_inventario: Decimal
    total_movimientos_entrada: int
    total_movimientos_salida: int

    @classmethod
    def from_json(cls, value: object) -> "ResumenInventario":
        if not isinstance(value, dict):
            raise ValueError("Resumen inválido.")
        datos = {}
        for campo in cls.__dataclass_fields__:
            dato = value.get(campo)
            if campo == "valor_total_inventario":
                if not isinstance(dato, str) or not re.fullmatch(r"[0-9]+\.[0-9]{2}", dato):
                    raise ValueError("Valor de inventario inválido.")
                datos[campo] = Decimal(dato)
            elif type(dato) is int and dato >= 0:
                datos[campo] = dato
            else:
                raise ValueError(f"Indicador inválido: {campo}.")
        return cls(**datos)


@dataclass(frozen=True)
class Raza:
    nombre: str
    subrazas: tuple[str, ...]

    @classmethod
    def from_json(cls, value: object) -> "Raza":
        match value:
            case {"raza": str(nombre), "subrazas": list(subrazas)} if nombre:
                if all(isinstance(item, str) for item in subrazas):
                    return cls(nombre, tuple(subrazas))
        raise ValueError("Raza inválida.")


@dataclass(frozen=True)
class Gato:
    id: str
    url: str
    etiquetas: tuple[str, ...]

    @classmethod
    def from_json(cls, value: object) -> "Gato":
        match value:
            case {"id": str(identifier), "url": str(url), "etiquetas": list(etiquetas)} if identifier and url:
                if all(isinstance(item, str) for item in etiquetas):
                    return cls(identifier, url, tuple(etiquetas))
        raise ValueError("Recurso de gato inválido.")


@dataclass(frozen=True)
class RecursosMascotas:
    razas: tuple[Raza, ...] | None
    gato: Gato | None
    errores: dict[str, str]

    @classmethod
    def from_json(cls, value: object) -> "RecursosMascotas":
        match value:
            case {"data": {"dog_ceo": razas, "cataas": gato}, "errores": dict(errores)}:
                if razas is not None and not isinstance(razas, list):
                    raise ValueError("Lista de razas inválida.")
                faltantes = {key for key, dato in (("dog_ceo", razas), ("cataas", gato)) if dato is None}
                if set(errores) != faltantes or not all(isinstance(text, str) and text for text in errores.values()):
                    raise ValueError("Errores de proveedores inválidos.")
                return cls(
                    None if razas is None else tuple(map(Raza.from_json, razas)),
                    None if gato is None else Gato.from_json(gato),
                    errores.copy(),
                )
        raise ValueError("Respuesta de recursos inválida.")


@dataclass(frozen=True)
class Pagina[T]:
    registros: tuple[T, ...]
    actual: int
    ultima: int
    total: int | None = None
    meta: dict[str, object] | None = field(default=None, compare=False)

    @classmethod
    def from_json(cls, value: object, parse: Callable[[object], T]) -> "Pagina[T]":
        match value:
            case {"data": list(registros), "meta": {"current_page": int(actual), "last_page": int(ultima)} as meta}:
                if type(actual) is int and actual > 0 and type(ultima) is int and ultima > 0:
                    total = meta.get("total")
                    if "total" not in meta or (type(total) is int and total >= 0):
                        return cls(tuple(map(parse, registros)), actual, ultima, total, meta)
        raise ValueError("Paginación inválida.")
