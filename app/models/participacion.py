"""Postulación de un emprendimiento a una feria (entidad asociativa N:M)."""

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.dominio.errores import ReglaDeNegocioVioladaError
from app.models.enums import EstadoParticipacion, columna_enum

if TYPE_CHECKING:
    from app.models.emprendimiento import Emprendimiento
    from app.models.feria import Feria

Estado = EstadoParticipacion

# Máquina de estados: desde cada estado, a cuáles se puede pasar.
# Una tabla en lugar de una cadena de if/elif: más fácil de leer y de cambiar.
TRANSICIONES_PERMITIDAS: dict[Estado, set[Estado]] = {
    Estado.PENDIENTE: {Estado.APROBADA, Estado.EN_ESPERA, Estado.RECHAZADA, Estado.BAJA},
    Estado.EN_ESPERA: {Estado.APROBADA, Estado.RECHAZADA, Estado.BAJA},
    Estado.APROBADA: {Estado.BAJA},
    Estado.RECHAZADA: set(),
    Estado.BAJA: set(),
}


class Participacion(Base):
    __tablename__ = "participaciones"
    __table_args__ = (
        UniqueConstraint("emprendimiento_id", "feria_id", name="uq_emprendimiento_feria"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    emprendimiento_id: Mapped[int] = mapped_column(
        ForeignKey("emprendimientos.id", ondelete="CASCADE")
    )
    feria_id: Mapped[int] = mapped_column(ForeignKey("ferias.id", ondelete="CASCADE"))
    estado: Mapped[Estado] = mapped_column(
        columna_enum(Estado, "estado_participacion"), default=Estado.PENDIENTE
    )
    fecha_solicitud: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    emprendimiento: Mapped["Emprendimiento"] = relationship(back_populates="participaciones")
    feria: Mapped["Feria"] = relationship(back_populates="participaciones")

    def __init__(self, **campos: object) -> None:
        # El default de la columna recién se aplica al guardar en la base;
        # así el objeto ya nace con su estado inicial correcto.
        campos.setdefault("estado", Estado.PENDIENTE)
        super().__init__(**campos)

    @property
    def esta_aprobada(self) -> bool:
        return self.estado == Estado.APROBADA

    @property
    def esta_en_espera(self) -> bool:
        return self.estado == Estado.EN_ESPERA

    def aprobar(self) -> None:
        self._cambiar_estado(Estado.APROBADA)

    def pasar_a_espera(self) -> None:
        self._cambiar_estado(Estado.EN_ESPERA)

    def rechazar(self) -> None:
        self._cambiar_estado(Estado.RECHAZADA)

    def dar_de_baja(self) -> None:
        self._cambiar_estado(Estado.BAJA)

    def _cambiar_estado(self, nuevo: Estado) -> None:
        if nuevo not in TRANSICIONES_PERMITIDAS[self.estado]:
            raise ReglaDeNegocioVioladaError(
                f"Una postulación '{self.estado.value}' no puede pasar a '{nuevo.value}'"
            )
        self.estado = nuevo
