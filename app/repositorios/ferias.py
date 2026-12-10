from typing import Protocol

from sqlalchemy import select

from app.models import EstadoFeria, Feria, Participacion
from app.repositorios.base import RepositorioSQL


class RepositorioFerias(Protocol):
    def obtener(self, id_: int) -> Feria: ...
    def obtener_para_modificar(self, id_: int) -> Feria: ...
    def listar(self, estado: EstadoFeria | None = None) -> list[Feria]: ...
    def agregar(self, entidad: Feria) -> Feria: ...
    def guardar(self) -> None: ...


class RepositorioFeriasSQL(RepositorioSQL[Feria]):
    modelo = Feria
    nombre = "La feria"

    def obtener_para_modificar(self, id_: int) -> Feria:
        """Carga la feria bloqueando su fila hasta el commit (SELECT ... FOR UPDATE).

        Evita que dos pedidos simultáneos aprueben el último puesto libre
        y la feria termine con más puestos ocupados que su cupo.
        """
        self._db.get(Feria, id_, with_for_update=True)
        return self.obtener(id_)

    def listar(self, estado: EstadoFeria | None = None) -> list[Feria]:
        consulta = select(Feria).order_by(Feria.fecha, Feria.id)
        if estado is not None:
            consulta = consulta.where(Feria.estado == estado)
        return list(self._db.scalars(consulta))


class RepositorioParticipaciones(Protocol):
    def obtener(self, id_: int) -> Participacion: ...


class RepositorioParticipacionesSQL(RepositorioSQL[Participacion]):
    modelo = Participacion
    nombre = "La postulación"
