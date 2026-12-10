from typing import Annotated

from fastapi import APIRouter, Depends, Request, status
from fastapi.security import OAuth2PasswordRequestForm

from app.api.dependencias import ServicioAutenticacionDep, UsuarioActual
from app.core.limitador import LIMITE_AUTENTICACION, limitador
from app.schemas.usuario import TokenRespuesta, UsuarioRegistro, UsuarioRespuesta

router = APIRouter(prefix="/auth", tags=["Autenticación"])

# Nota: slowapi necesita el parámetro `request` en las rutas que limita.


@router.post(
    "/registro",
    status_code=status.HTTP_201_CREATED,
    response_model=UsuarioRespuesta,
    summary="Registrarse como emprendedor",
)
@limitador.limit(LIMITE_AUTENTICACION)
def registrarse(request: Request, datos: UsuarioRegistro, servicio: ServicioAutenticacionDep):
    return servicio.registrar_emprendedor(datos)


@router.post("/login", response_model=TokenRespuesta, summary="Iniciar sesión y obtener el token")
@limitador.limit(LIMITE_AUTENTICACION)
def iniciar_sesion(
    request: Request,
    formulario: Annotated[OAuth2PasswordRequestForm, Depends()],
    servicio: ServicioAutenticacionDep,
):
    """En el formulario, el campo `username` es el email."""
    token = servicio.iniciar_sesion(formulario.username, formulario.password)
    return TokenRespuesta(access_token=token)


@router.get("/yo", response_model=UsuarioRespuesta, summary="Ver mis datos")
def ver_mis_datos(usuario: UsuarioActual):
    return usuario
