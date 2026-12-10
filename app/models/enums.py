"""Valores permitidos (roles y estados) y cómo se guardan en la base."""

import enum

from sqlalchemy import Enum


class Rol(enum.StrEnum):
    ORGANIZADOR = "organizador"
    EMPRENDEDOR = "emprendedor"


class EstadoFeria(enum.StrEnum):
    ABIERTA = "abierta"
    CERRADA = "cerrada"
    CANCELADA = "cancelada"


class EstadoParticipacion(enum.StrEnum):
    PENDIENTE = "pendiente"
    APROBADA = "aprobada"
    EN_ESPERA = "en_espera"
    RECHAZADA = "rechazada"
    BAJA = "baja"


class EstadoPresentacion(enum.StrEnum):
    PRESENTADO = "presentado"
    VALIDADO = "validado"
    OBSERVADO = "observado"


def columna_enum(tipo: type[enum.Enum], nombre: str) -> Enum:
    """Guarda el valor legible del enum ("organizador") como texto.

    Los CHECK que limitan los valores en la base los crean las migraciones.
    """
    return Enum(
        tipo,
        name=nombre,
        native_enum=False,
        length=20,
        values_callable=lambda miembros: [miembro.value for miembro in miembros],
    )
