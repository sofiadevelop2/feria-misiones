"""Punto de entrada: arma la aplicación juntando configuración, errores y rutas.

Este archivo no tiene lógica de negocio; solo conecta las piezas.
"""

from fastapi import FastAPI

from app.api.rutas import autenticacion, emprendimientos, ferias, requisitos, salud
from app.core.limitador import registrar_limitador
from app.core.logging import configurar_logging
from app.core.manejo_errores import registrar_manejadores_de_errores


def crear_app() -> FastAPI:
    configurar_logging()
    aplicacion = FastAPI(
        title="FeriaMisiones API",
        description="Gestión de la inscripción de emprendedores a ferias de Misiones.",
    )
    registrar_manejadores_de_errores(aplicacion)
    registrar_limitador(aplicacion)

    for modulo in (salud, autenticacion, requisitos, emprendimientos, ferias):
        aplicacion.include_router(modulo.router)

    @aplicacion.get("/", summary="Bienvenida", tags=["Diagnóstico"])
    def raiz() -> dict[str, str]:
        return {"mensaje": "FeriaMisiones API"}

    return aplicacion


app = crear_app()
