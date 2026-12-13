"""Verifica que cada error de dominio se traduzca al código HTTP correcto."""

import pytest
from fastapi import FastAPI, status
from fastapi.testclient import TestClient

from app.core.manejo_errores import registrar_manejadores_de_errores
from app.dominio.errores import (
    ConflictoError,
    PermisoDenegadoError,
    RecursoNoEncontradoError,
    ReglaDeNegocioVioladaError,
)


def crear_cliente(error: Exception) -> TestClient:
    app = FastAPI()
    registrar_manejadores_de_errores(app)

    @app.get("/probar")
    def lanzar_error() -> None:
        raise error

    return TestClient(app, raise_server_exceptions=False)


@pytest.mark.parametrize(
    ("error", "codigo_esperado"),
    [
        (RecursoNoEncontradoError("no existe"), status.HTTP_404_NOT_FOUND),
        (ConflictoError("ya existe"), status.HTTP_409_CONFLICT),
        (PermisoDenegadoError("no podés"), status.HTTP_403_FORBIDDEN),
        (ReglaDeNegocioVioladaError("no se permite"), status.HTTP_400_BAD_REQUEST),
    ],
)
def test_error_de_dominio_se_traduce_a_su_codigo(error, codigo_esperado):
    respuesta = crear_cliente(error).get("/probar")

    assert respuesta.status_code == codigo_esperado
    assert respuesta.json() == {"detail": error.mensaje}


def test_error_inesperado_devuelve_500_sin_detalles_internos():
    respuesta = crear_cliente(ValueError("contraseña de la base: 1234")).get("/probar")

    assert respuesta.status_code == status.HTTP_500_INTERNAL_SERVER_ERROR
    assert respuesta.json() == {"detail": "Error interno del servidor"}
