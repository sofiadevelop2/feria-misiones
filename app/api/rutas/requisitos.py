from fastapi import APIRouter, status

from app.api.dependencias import ServicioRequisitosDep, SoloOrganizador, UsuarioActual
from app.schemas.requisito import RequisitoEntrada, RequisitoRespuesta

router = APIRouter(prefix="/requisitos", tags=["Requisitos"])


@router.get(
    "",
    response_model=list[RequisitoRespuesta],
    summary="Listar los requisitos para participar (cualquier usuario logueado)",
)
def listar_requisitos(_: UsuarioActual, servicio: ServicioRequisitosDep):
    return servicio.listar()


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=RequisitoRespuesta,
    summary="Crear un requisito (solo organizador)",
)
def crear_requisito(datos: RequisitoEntrada, _: SoloOrganizador, servicio: ServicioRequisitosDep):
    return servicio.crear(datos)


@router.put(
    "/{requisito_id}",
    response_model=RequisitoRespuesta,
    summary="Editar un requisito (solo organizador)",
)
def editar_requisito(
    requisito_id: int, datos: RequisitoEntrada, _: SoloOrganizador, servicio: ServicioRequisitosDep
):
    return servicio.editar(requisito_id, datos)


@router.delete(
    "/{requisito_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Borrar un requisito que nadie presentó todavía (solo organizador)",
)
def eliminar_requisito(
    requisito_id: int, _: SoloOrganizador, servicio: ServicioRequisitosDep
) -> None:
    servicio.eliminar(requisito_id)
