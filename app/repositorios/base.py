"""Operaciones comunes a todos los repositorios (DRY: se escriben una sola vez)."""

from sqlalchemy.orm import Session

from app.core.database import Base
from app.dominio.errores import RecursoNoEncontradoError


class RepositorioSQL[Modelo: Base]:
    """Repositorio genérico. Cada repositorio concreto indica su `modelo` y su `nombre`."""

    modelo: type[Modelo]
    nombre: str  # para los mensajes de error, ej.: "La feria"

    def __init__(self, db: Session) -> None:
        self._db = db

    def buscar_por_id(self, id_: int) -> Modelo | None:
        return self._db.get(self.modelo, id_)

    def obtener(self, id_: int) -> Modelo:
        """Como buscar_por_id, pero si no existe lanza 404."""
        entidad = self.buscar_por_id(id_)
        if entidad is None:
            raise RecursoNoEncontradoError(f"{self.nombre} con id {id_} no existe")
        return entidad

    def agregar(self, entidad: Modelo) -> Modelo:
        self._db.add(entidad)
        self.guardar()
        self._db.refresh(entidad)
        return entidad

    def eliminar(self, entidad: Modelo) -> None:
        self._db.delete(entidad)
        self.guardar()

    def guardar(self) -> None:
        """Confirma los cambios hechos sobre entidades ya cargadas."""
        self._db.commit()
