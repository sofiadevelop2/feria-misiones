"""Traduce los errores de dominio a respuestas HTTP, en un solo lugar."""

import logging

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError

from app.dominio.errores import (
    ConflictoError,
    DominioError,
    NoAutenticadoError,
    PermisoDenegadoError,
    RecursoNoEncontradoError,
    ReglaDeNegocioVioladaError,
)

logger = logging.getLogger(__name__)

CODIGO_POR_ERROR: dict[type[DominioError], int] = {
    RecursoNoEncontradoError: status.HTTP_404_NOT_FOUND,
    ConflictoError: status.HTTP_409_CONFLICT,
    NoAutenticadoError: status.HTTP_401_UNAUTHORIZED,
    PermisoDenegadoError: status.HTTP_403_FORBIDDEN,
    ReglaDeNegocioVioladaError: status.HTTP_400_BAD_REQUEST,
}


async def _manejar_error_de_dominio(_: Request, error: DominioError) -> JSONResponse:
    codigo = CODIGO_POR_ERROR.get(type(error), status.HTTP_400_BAD_REQUEST)
    logger.info("Error de dominio %s: %s", type(error).__name__, error.mensaje)
    # El estándar HTTP pide este encabezado en las respuestas 401
    encabezados = {"WWW-Authenticate": "Bearer"} if codigo == status.HTTP_401_UNAUTHORIZED else None
    return JSONResponse(status_code=codigo, content={"detail": error.mensaje}, headers=encabezados)


async def _manejar_violacion_de_restriccion(_: Request, error: IntegrityError) -> JSONResponse:
    # Llega acá si la BASE rechazó algo que el código no alcanzó a frenar,
    # por ejemplo dos postulaciones iguales enviadas al mismo tiempo (UNIQUE).
    logger.warning("La base rechazó la operación: %s", error.orig)
    return JSONResponse(
        status_code=status.HTTP_409_CONFLICT,
        content={"detail": "La operación choca con un dato que ya existe"},
    )


async def _manejar_error_inesperado(request: Request, _: Exception) -> JSONResponse:
    # Diagnóstico: se registra el error completo (traceback) en el log,
    # pero al cliente nunca se le muestran detalles internos.
    logger.exception("Error inesperado en %s %s", request.method, request.url.path)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "Error interno del servidor"},
    )


def registrar_manejadores_de_errores(app: FastAPI) -> None:
    app.add_exception_handler(DominioError, _manejar_error_de_dominio)
    app.add_exception_handler(IntegrityError, _manejar_violacion_de_restriccion)
    app.add_exception_handler(Exception, _manejar_error_inesperado)
