"""Casos de uso del catálogo de requisitos (lo gestiona el organizador)."""

import logging

from app.dominio.errores import ConflictoError, ReglaDeNegocioVioladaError
from app.models import Requisito
from app.repositorios.requisitos import RepositorioRequisitos
from app.schemas.requisito import RequisitoEntrada

logger = logging.getLogger(__name__)


class ServicioRequisitos:
    def __init__(self, requisitos: RepositorioRequisitos) -> None:
        self._requisitos = requisitos

    def listar(self) -> list[Requisito]:
        return self._requisitos.listar()

    def crear(self, datos: RequisitoEntrada) -> Requisito:
        self._verificar_nombre_libre(datos.nombre)
        requisito = self._requisitos.agregar(Requisito(**datos.model_dump()))
        logger.info("Requisito %s creado: %s", requisito.id, requisito.nombre)
        return requisito

    def editar(self, requisito_id: int, datos: RequisitoEntrada) -> Requisito:
        requisito = self._requisitos.obtener(requisito_id)
        self._verificar_nombre_libre(datos.nombre, excepto=requisito)
        requisito.actualizar(**datos.model_dump())
        self._requisitos.guardar()
        return requisito

    def eliminar(self, requisito_id: int) -> None:
        """Solo se borra si nadie lo presentó: así no se pierde el historial de presentaciones."""
        requisito = self._requisitos.obtener(requisito_id)
        if requisito.fue_presentado:
            raise ReglaDeNegocioVioladaError(
                f"No se puede borrar '{requisito.nombre}': ya hay emprendimientos que lo "
                "presentaron"
            )
        self._requisitos.eliminar(requisito)
        logger.info("Requisito %s eliminado", requisito_id)

    def _verificar_nombre_libre(self, nombre: str, excepto: Requisito | None = None) -> None:
        existente = self._requisitos.buscar_por_nombre(nombre)
        if existente is not None and existente is not excepto:
            raise ConflictoError(f"Ya existe el requisito '{nombre}'")
