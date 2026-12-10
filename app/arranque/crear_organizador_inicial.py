"""Crea el organizador inicial si todavía no existe.

Se ejecuta en el servicio `migracion` de docker-compose, después de las migraciones.
Es idempotente: si el usuario ya existe, no hace nada.

Uso manual:  python -m app.arranque.crear_organizador_inicial
"""

import logging

from app.core.config import settings
from app.core.database import SessionLocal
from app.core.logging import configurar_logging
from app.repositorios.usuarios import RepositorioUsuariosSQL
from app.servicios.autenticacion import ServicioAutenticacion

logger = logging.getLogger(__name__)


def crear_organizador_inicial() -> None:
    with SessionLocal() as db:
        repositorio = RepositorioUsuariosSQL(db)
        if repositorio.buscar_por_email(settings.organizador_inicial_email) is not None:
            logger.info("El organizador inicial ya existe: no se crea de nuevo")
            return
        ServicioAutenticacion(repositorio).crear_organizador(
            nombre="Organización FeriaMisiones",
            email=settings.organizador_inicial_email,
            password=settings.organizador_inicial_password,
        )
        logger.info("Organizador inicial creado: %s", settings.organizador_inicial_email)


if __name__ == "__main__":
    configurar_logging()
    crear_organizador_inicial()
