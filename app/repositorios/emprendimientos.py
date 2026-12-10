from typing import Protocol

from sqlalchemy import select

from app.models import Emprendimiento
from app.repositorios.base import RepositorioSQL


class RepositorioEmprendimientos(Protocol):
    def obtener(self, id_: int) -> Emprendimiento: ...
    def listar_de_usuario(self, usuario_id: int) -> list[Emprendimiento]: ...
    def listar(self) -> list[Emprendimiento]: ...
    def agregar(self, entidad: Emprendimiento) -> Emprendimiento: ...
    def guardar(self) -> None: ...


class RepositorioEmprendimientosSQL(RepositorioSQL[Emprendimiento]):
    modelo = Emprendimiento
    nombre = "El emprendimiento"

    def listar_de_usuario(self, usuario_id: int) -> list[Emprendimiento]:
        consulta = (
            select(Emprendimiento)
            .where(Emprendimiento.usuario_id == usuario_id)
            .order_by(Emprendimiento.id)
        )
        return list(self._db.scalars(consulta))

    def listar(self) -> list[Emprendimiento]:
        return list(self._db.scalars(select(Emprendimiento).order_by(Emprendimiento.id)))
