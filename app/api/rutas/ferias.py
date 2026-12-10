from fastapi import APIRouter, status

from app.api.dependencias import ServicioFeriasDep, SoloEmprendedor, SoloOrganizador, UsuarioActual
from app.models import EstadoFeria, EstadoParticipacion
from app.schemas.feria import (
    FeriaEntrada,
    FeriaRespuesta,
    PostulacionCrear,
    PostulacionRespuesta,
    ResultadoBaja,
)

router = APIRouter(tags=["Ferias y postulaciones"])


# ---------- Ferias ----------


@router.get("/ferias", response_model=list[FeriaRespuesta], summary="Listar ferias")
def listar_ferias(_: UsuarioActual, servicio: ServicioFeriasDep, estado: EstadoFeria | None = None):
    return servicio.listar(estado)


@router.get("/ferias/{feria_id}", response_model=FeriaRespuesta, summary="Ver una feria")
def ver_feria(feria_id: int, _: UsuarioActual, servicio: ServicioFeriasDep):
    return servicio.obtener(feria_id)


@router.post(
    "/ferias",
    status_code=status.HTTP_201_CREATED,
    response_model=FeriaRespuesta,
    summary="Crear una feria (organizador)",
)
def crear_feria(datos: FeriaEntrada, usuario: SoloOrganizador, servicio: ServicioFeriasDep):
    return servicio.crear(datos, usuario)


@router.put(
    "/ferias/{feria_id}",
    response_model=FeriaRespuesta,
    summary="Editar mi feria (si se agranda el cupo, suben los primeros en espera)",
)
def editar_feria(
    feria_id: int, datos: FeriaEntrada, usuario: SoloOrganizador, servicio: ServicioFeriasDep
):
    return servicio.editar(feria_id, datos, usuario)


@router.post(
    "/ferias/{feria_id}/cerrar",
    response_model=FeriaRespuesta,
    summary="Cerrar la inscripción de una feria (su organizador)",
)
def cerrar_feria(feria_id: int, usuario: SoloOrganizador, servicio: ServicioFeriasDep):
    return servicio.cerrar(feria_id, usuario)


@router.post(
    "/ferias/{feria_id}/cancelar",
    response_model=FeriaRespuesta,
    summary="Cancelar una feria (su organizador)",
)
def cancelar_feria(feria_id: int, usuario: SoloOrganizador, servicio: ServicioFeriasDep):
    return servicio.cancelar(feria_id, usuario)


# ---------- Postulaciones ----------


@router.post(
    "/ferias/{feria_id}/postulaciones",
    status_code=status.HTTP_201_CREATED,
    response_model=PostulacionRespuesta,
    summary="Postular mi emprendimiento a una feria abierta (queda pendiente)",
)
def postularse(
    feria_id: int, datos: PostulacionCrear, usuario: SoloEmprendedor, servicio: ServicioFeriasDep
):
    return servicio.postular(feria_id, datos.emprendimiento_id, usuario)


@router.get(
    "/ferias/{feria_id}/postulaciones",
    response_model=list[PostulacionRespuesta],
    summary="Ver las postulaciones de mi feria en orden de llegada, filtrando por estado",
)
def listar_postulaciones(
    feria_id: int,
    usuario: SoloOrganizador,
    servicio: ServicioFeriasDep,
    estado: EstadoParticipacion | None = None,
):
    return servicio.listar_postulaciones(feria_id, usuario, estado)


@router.post(
    "/postulaciones/{postulacion_id}/aprobar",
    response_model=PostulacionRespuesta,
    summary="Aprobar una postulación (exige requisitos validados; sin cupo, queda en espera)",
)
def aprobar_postulacion(postulacion_id: int, usuario: SoloOrganizador, servicio: ServicioFeriasDep):
    return servicio.aprobar_postulacion(postulacion_id, usuario)


@router.post(
    "/postulaciones/{postulacion_id}/rechazar",
    response_model=PostulacionRespuesta,
    summary="Rechazar una postulación (organizador de la feria)",
)
def rechazar_postulacion(
    postulacion_id: int, usuario: SoloOrganizador, servicio: ServicioFeriasDep
):
    return servicio.rechazar_postulacion(postulacion_id, usuario)


@router.post(
    "/postulaciones/{postulacion_id}/baja",
    response_model=ResultadoBaja,
    summary="Dar de baja una postulación: si liberó un puesto, sube el primero en espera",
)
def dar_de_baja(postulacion_id: int, usuario: UsuarioActual, servicio: ServicioFeriasDep):
    baja, promovida = servicio.dar_de_baja(postulacion_id, usuario)
    return ResultadoBaja(
        baja=PostulacionRespuesta.model_validate(baja),
        promovida_desde_lista_de_espera=(
            PostulacionRespuesta.model_validate(promovida) if promovida else None
        ),
    )
