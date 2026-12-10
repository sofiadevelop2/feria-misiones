from typing import Protocol

from sqlalchemy import func, select

from app.models import Requisito
from app.repositorios.base import RepositorioSQL


class RepositorioRequisitos(Protocol):
    def obtener(self, id_: int) -> Requisito: ...
    def listar(self) -> list[Requisito]: ...
    def buscar_por_nombre(self, nombre: str) -> Requisito | None: ...
    def agregar(self, entidad: Requisito) -> Requisito: ...
    def eliminar(self, entidad: Requisito) -> None: ...
    def guardar(self) -> None: ...


class RepositorioRequisitosSQL(RepositorioSQL[Requisito]):
    modelo = Requisito
    nombre = "El requisito"

    def listar(self) -> list[Requisito]:
        return list(self._db.scalars(select(Requisito).order_by(Requisito.id)))

    def buscar_por_nombre(self, nombre: str) -> Requisito | None:
        consulta = select(Requisito).where(func.lower(Requisito.nombre) == nombre.strip().lower())
        return self._db.scalars(consulta).first()
