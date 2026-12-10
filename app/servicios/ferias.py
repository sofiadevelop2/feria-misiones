"""Casos de uso de ferias y postulaciones (con cupo y lista de espera)."""

import logging

from app.models import EstadoFeria, EstadoParticipacion, Feria, Participacion, Usuario
from app.repositorios.emprendimientos import RepositorioEmprendimientos
from app.repositorios.ferias import RepositorioFerias, RepositorioParticipaciones
from app.repositorios.requisitos import RepositorioRequisitos
from app.schemas.feria import FeriaEntrada

logger = logging.getLogger(__name__)


class ServicioFerias:
    def __init__(
        self,
        ferias: RepositorioFerias,
        participaciones: RepositorioParticipaciones,
        emprendimientos: RepositorioEmprendimientos,
        requisitos: RepositorioRequisitos,
    ) -> None:
        self._ferias = ferias
        self._participaciones = participaciones
        self._emprendimientos = emprendimientos
        self._requisitos = requisitos

    # ---------- Ferias ----------

    def crear(self, datos: FeriaEntrada, organizador: Usuario) -> Feria:
        feria = self._ferias.agregar(Feria(**datos.model_dump(), organizador_id=organizador.id))
        logger.info("Feria %s creada por organizador %s", feria.id, organizador.id)
        return feria

    def listar(self, estado: EstadoFeria | None) -> list[Feria]:
        return self._ferias.listar(estado)

    def obtener(self, feria_id: int) -> Feria:
        return self._ferias.obtener(feria_id)

    def editar(self, feria_id: int, datos: FeriaEntrada, organizador: Usuario) -> Feria:
        feria = self._obtener_propia(feria_id, organizador, bloquear=True)
        promovidas = feria.actualizar(**datos.model_dump())
        self._ferias.guardar()
        if promovidas:
            logger.info("Feria %s: subieron %s desde la espera", feria_id, len(promovidas))
        return feria

    def cerrar(self, feria_id: int, organizador: Usuario) -> Feria:
        feria = self._obtener_propia(feria_id, organizador)
        feria.cerrar()
        self._ferias.guardar()
        logger.info("Feria %s cerrada", feria_id)
        return feria

    def cancelar(self, feria_id: int, organizador: Usuario) -> Feria:
        feria = self._obtener_propia(feria_id, organizador)
        feria.cancelar()
        self._ferias.guardar()
        logger.info("Feria %s cancelada", feria_id)
        return feria

    # ---------- Postulaciones ----------

    def postular(self, feria_id: int, emprendimiento_id: int, usuario: Usuario) -> Participacion:
        emprendimiento = self._emprendimientos.obtener(emprendimiento_id)
        emprendimiento.verificar_que_pertenece_a(usuario.id)
        feria = self._ferias.obtener(feria_id)
        participacion = feria.recibir_postulacion(emprendimiento)
        self._ferias.guardar()
        logger.info("Emprendimiento %s se postuló a la feria %s", emprendimiento_id, feria_id)
        return participacion

    def listar_postulaciones(
        self, feria_id: int, organizador: Usuario, estado: EstadoParticipacion | None = None
    ) -> list[Participacion]:
        feria = self._obtener_propia(feria_id, organizador)
        postulaciones = [p for p in feria.participaciones if estado is None or p.estado == estado]
        return sorted(postulaciones, key=lambda p: p.fecha_solicitud)

    def aprobar_postulacion(self, participacion_id: int, organizador: Usuario) -> Participacion:
        participacion, feria = self._obtener_para_organizador(participacion_id, organizador)
        feria.aprobar_postulacion(participacion, self._requisitos.listar())
        self._ferias.guardar()
        logger.info("Postulación %s quedó '%s'", participacion_id, participacion.estado.value)
        return participacion

    def rechazar_postulacion(self, participacion_id: int, organizador: Usuario) -> Participacion:
        participacion, feria = self._obtener_para_organizador(participacion_id, organizador)
        feria.rechazar_postulacion(participacion)
        self._ferias.guardar()
        return participacion

    def dar_de_baja(
        self, participacion_id: int, usuario: Usuario
    ) -> tuple[Participacion, Participacion | None]:
        """La puede dar de baja el dueño del emprendimiento o el organizador de la feria."""
        participacion = self._participaciones.obtener(participacion_id)
        feria = self._ferias.obtener_para_modificar(participacion.feria_id)
        if not feria.es_organizada_por(usuario.id):
            participacion.emprendimiento.verificar_que_pertenece_a(usuario.id)
        promovida = feria.dar_de_baja(participacion)
        self._ferias.guardar()
        if promovida is not None:
            logger.info("Postulación %s subió desde la lista de espera", promovida.id)
        return participacion, promovida

    # ---------- Privados ----------

    def _obtener_propia(self, feria_id: int, organizador: Usuario, bloquear: bool = False) -> Feria:
        # bloquear=True cuando la operación puede cambiar quién ocupa un puesto (el cupo)
        if bloquear:
            feria = self._ferias.obtener_para_modificar(feria_id)
        else:
            feria = self._ferias.obtener(feria_id)
        feria.verificar_organizador(organizador.id)
        return feria

    def _obtener_para_organizador(
        self, participacion_id: int, organizador: Usuario
    ) -> tuple[Participacion, Feria]:
        participacion = self._participaciones.obtener(participacion_id)
        feria = self._ferias.obtener_para_modificar(participacion.feria_id)
        feria.verificar_organizador(organizador.id)
        return participacion, feria
