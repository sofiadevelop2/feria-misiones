"""Requisitos que pide la organización (monotributo, carnet de manipulación, fotos...)
y la presentación de cada requisito por parte de un emprendimiento (N:M)."""

from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.dominio.errores import ReglaDeNegocioVioladaError
from app.models.enums import EstadoPresentacion, columna_enum

if TYPE_CHECKING:
    from app.models.emprendimiento import Emprendimiento


class Requisito(Base):
    __tablename__ = "requisitos"

    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(100), unique=True)
    descripcion: Mapped[str | None] = mapped_column(Text)

    presentaciones: Mapped[list["PresentacionRequisito"]] = relationship(
        back_populates="requisito", cascade="all, delete-orphan"
    )

    @property
    def fue_presentado(self) -> bool:
        return bool(self.presentaciones)

    def actualizar(self, nombre: str, descripcion: str | None) -> None:
        self.nombre = nombre
        self.descripcion = descripcion


class PresentacionRequisito(Base):
    """Entidad asociativa N:M entre Emprendimiento y Requisito."""

    __tablename__ = "presentaciones_requisito"
    __table_args__ = (
        UniqueConstraint("emprendimiento_id", "requisito_id", name="uq_emprendimiento_requisito"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    emprendimiento_id: Mapped[int] = mapped_column(
        ForeignKey("emprendimientos.id", ondelete="CASCADE")
    )
    requisito_id: Mapped[int] = mapped_column(ForeignKey("requisitos.id", ondelete="CASCADE"))
    estado: Mapped[EstadoPresentacion] = mapped_column(
        columna_enum(EstadoPresentacion, "estado_presentacion"),
        default=EstadoPresentacion.PRESENTADO,
    )
    comentario: Mapped[str | None] = mapped_column(Text)
    observacion: Mapped[str | None] = mapped_column(Text)

    emprendimiento: Mapped["Emprendimiento"] = relationship(back_populates="presentaciones")
    requisito: Mapped["Requisito"] = relationship(back_populates="presentaciones")

    def __init__(self, **campos: object) -> None:
        # El default de la columna recién se aplica al guardar en la base;
        # así el objeto ya nace con su estado inicial correcto.
        campos.setdefault("estado", EstadoPresentacion.PRESENTADO)
        super().__init__(**campos)

    @property
    def esta_validada(self) -> bool:
        return self.estado == EstadoPresentacion.VALIDADO

    def validar(self) -> None:
        self.estado = EstadoPresentacion.VALIDADO
        self.observacion = None

    def observar(self, motivo: str) -> None:
        if not motivo.strip():
            raise ReglaDeNegocioVioladaError("Para observar un requisito hay que indicar el motivo")
        self.estado = EstadoPresentacion.OBSERVADO
        self.observacion = motivo

    def volver_a_presentar(self, comentario: str | None) -> None:
        """El emprendedor corrige lo observado y lo presenta de nuevo."""
        if self.estado != EstadoPresentacion.OBSERVADO:
            raise ReglaDeNegocioVioladaError("Solo se vuelve a presentar un requisito observado")
        self.estado = EstadoPresentacion.PRESENTADO
        self.comentario = comentario
