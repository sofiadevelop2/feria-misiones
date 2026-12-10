"""Acceso a datos de usuarios.

`RepositorioUsuarios` es el contrato (qué se puede hacer). Los servicios dependen
del contrato, no de SQLAlchemy: así en los tests se usa una versión en memoria
(principio de inversión de dependencias).
"""

from typing import Protocol

from sqlalchemy import select

from app.models import Usuario
from app.repositorios.base import RepositorioSQL


class RepositorioUsuarios(Protocol):
    def buscar_por_id(self, id_: int) -> Usuario | None: ...
    def buscar_por_email(self, email: str) -> Usuario | None: ...
    def agregar(self, entidad: Usuario) -> Usuario: ...


class RepositorioUsuariosSQL(RepositorioSQL[Usuario]):
    modelo = Usuario
    nombre = "El usuario"

    def buscar_por_email(self, email: str) -> Usuario | None:
        consulta = select(Usuario).where(Usuario.email == email.lower())
        return self._db.scalars(consulta).first()
