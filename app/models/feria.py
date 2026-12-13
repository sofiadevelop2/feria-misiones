from datetime import UTC, date, datetime
from typing import TYPE_CHECKING

from sqlalchemy import Date, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.dominio.errores import (
    ConflictoError,
    RecursoNoEncontradoError,
    ReglaDeNegocioVioladaError,
)
from app.models.enums import EstadoFeria, EstadoParticipacion, columna_enum
from app.models.participacion import Participacion

if TYPE_CHECKING:
    from collections.abc import Iterable

    from app.models.emprendimiento import Emprendimiento
    from app.models.requisito import Requisito
    from app.models.usuario import Usuario


class Feria(Base):
    __tablename__ = "ferias"

    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(100))
    lugar: Mapped[str] = mapped_column(String(120))
    fecha: Mapped[date] = mapped_column(Date)
    cupo_puestos: Mapped[int]
    estado: Mapped[EstadoFeria] = mapped_column(
        columna_enum(EstadoFeria, "estado_feria"), default=EstadoFeria.ABIERTA
    )
    organizador_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"))

    organizador: Mapped["Usuario"] = relationship(back_populates="ferias_organizadas")
    participaciones: Mapped[list["Participacion"]] = relationship(
        back_populates="feria", cascade="all, delete-orphan"
    )

    def __init__(self, **campos: object) -> None:
        # El default de la columna recién se aplica al guardar en la base;
        # así el objeto ya nace con su estado inicial correcto.
        campos.setdefault("estado", EstadoFeria.ABIERTA)
        super().__init__(**campos)

    # ---------- Consultas ----------

    @property
    def esta_abierta(self) -> bool:
        return self.estado == EstadoFeria.ABIERTA

    @property
    def esta_cancelada(self) -> bool:
        return self.estado == EstadoFeria.CANCELADA

    @property
    def puestos_ocupados(self) -> int:
        return sum(1 for p in self.participaciones if p.esta_aprobada)

    @property
    def tiene_cupo_libre(self) -> bool:
        return self.puestos_ocupados < self.cupo_puestos

    def es_organizada_por(self, usuario_id: int) -> bool:
        return self.organizador_id == usuario_id

    def verificar_organizador(self, usuario_id: int) -> None:
        if not self.es_organizada_por(usuario_id):
            # 404 y no 403: una feria de otro organizador, para este, no existe
            raise RecursoNoEncontradoError(f"La feria con id {self.id} no existe")

    def lista_de_espera(self) -> list[Participacion]:
        """Postulaciones en espera, de la más antigua a la más nueva."""
        en_espera = [p for p in self.participaciones if p.esta_en_espera]
        return sorted(en_espera, key=lambda p: p.fecha_solicitud)

    # ---------- Acciones sobre la feria ----------

    def actualizar(
        self, nombre: str, lugar: str, fecha: date, cupo_puestos: int
    ) -> list[Participacion]:
        """Edita los datos. Si se agranda el cupo, suben los primeros de la lista de espera.

        Devuelve las postulaciones que subieron.
        """
        self._verificar_que_no_esta_cancelada()
        if cupo_puestos < self.puestos_ocupados:
            raise ReglaDeNegocioVioladaError(
                f"El cupo no puede ser menor a los {self.puestos_ocupados} puestos ya aprobados"
            )
        self.nombre = nombre
        self.lugar = lugar
        self.fecha = fecha
        self.cupo_puestos = cupo_puestos
        return self._completar_cupo_desde_espera()

    def cerrar(self) -> None:
        """Cierra la inscripción: no recibe más postulaciones, pero se siguen evaluando."""
        if not self.esta_abierta:
            raise ReglaDeNegocioVioladaError("Solo se puede cerrar una feria abierta")
        self.estado = EstadoFeria.CERRADA

    def cancelar(self) -> None:
        """La feria no se hace: no recibe postulaciones ni se aprueban más."""
        self._verificar_que_no_esta_cancelada()
        self.estado = EstadoFeria.CANCELADA

    # ---------- Postulaciones ----------

    def recibir_postulacion(self, emprendimiento: "Emprendimiento") -> Participacion:
        if not self.esta_abierta:
            raise ReglaDeNegocioVioladaError("La feria no está abierta: no recibe postulaciones")
        if any(p.emprendimiento_id == emprendimiento.id for p in self.participaciones):
            raise ConflictoError("Este emprendimiento ya se postuló a esta feria")
        participacion = Participacion(
            emprendimiento=emprendimiento,
            emprendimiento_id=emprendimiento.id,
            estado=EstadoParticipacion.PENDIENTE,
            fecha_solicitud=datetime.now(UTC),
        )
        self.participaciones.append(participacion)
        return participacion

    def aprobar_postulacion(
        self, participacion: Participacion, catalogo: "Iterable[Requisito]"
    ) -> None:
        """Exige todos los requisitos validados. Si hay lugar la aprueba; si no, queda en espera."""
        self._verificar_que_no_esta_cancelada()
        participacion.emprendimiento.verificar_requisitos_validados(catalogo)
        if self.tiene_cupo_libre:
            participacion.aprobar()
        elif participacion.esta_en_espera:
            raise ReglaDeNegocioVioladaError("No hay cupo libre: sigue en la lista de espera")
        else:
            participacion.pasar_a_espera()

    def rechazar_postulacion(self, participacion: Participacion) -> None:
        participacion.rechazar()

    def dar_de_baja(self, participacion: Participacion) -> Participacion | None:
        """Da de baja una postulación. Si liberó un puesto, sube el primero de la lista de espera.

        Devuelve la postulación que subió (o None si no subió ninguna).
        """
        liberaba_un_puesto = participacion.esta_aprobada
        participacion.dar_de_baja()
        if not liberaba_un_puesto or self.esta_cancelada:
            return None
        promovidas = self._completar_cupo_desde_espera()
        return promovidas[0] if promovidas else None

    # ---------- Privados ----------

    def _verificar_que_no_esta_cancelada(self) -> None:
        if self.esta_cancelada:
            raise ReglaDeNegocioVioladaError("La feria está cancelada")

    def _completar_cupo_desde_espera(self) -> list[Participacion]:
        """Aprueba a los primeros de la lista de espera mientras quede lugar."""
        lugares_libres = self.cupo_puestos - self.puestos_ocupados
        promovidas = self.lista_de_espera()[: max(lugares_libres, 0)]
        for participacion in promovidas:
            participacion.aprobar()
        return promovidas
