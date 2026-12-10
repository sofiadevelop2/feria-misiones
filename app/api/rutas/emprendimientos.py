from fastapi import APIRouter, status

from app.api.dependencias import (
    ServicioEmprendimientosDep,
    SoloEmprendedor,
    SoloOrganizador,
    UsuarioActual,
)
from app.schemas.emprendimiento import (
    EmprendimientoEntrada,
    EmprendimientoRespuesta,
    MotivoEntrada,
    PresentacionCrear,
    PresentacionRespuesta,
    ProductoEntrada,
    ProductoRespuesta,
)
from app.schemas.feria import PostulacionRespuesta

router = APIRouter(prefix="/emprendimientos", tags=["Emprendimientos"])

RUTA_REQUISITO = "/{emprendimiento_id}/requisitos/{requisito_id}"
RUTA_PRODUCTO = "/{emprendimiento_id}/productos/{producto_id}"


# ---------- Emprendedor ----------


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    response_model=EmprendimientoRespuesta,
    summary="Registrar mi emprendimiento",
)
def crear_emprendimiento(
    datos: EmprendimientoEntrada, usuario: SoloEmprendedor, servicio: ServicioEmprendimientosDep
):
    return servicio.crear(datos, usuario)


@router.put(
    "/{emprendimiento_id}",
    response_model=EmprendimientoRespuesta,
    summary="Editar mi emprendimiento",
)
def editar_emprendimiento(
    emprendimiento_id: int,
    datos: EmprendimientoEntrada,
    usuario: SoloEmprendedor,
    servicio: ServicioEmprendimientosDep,
):
    return servicio.editar(emprendimiento_id, datos, usuario)


@router.get(
    "/mios", response_model=list[EmprendimientoRespuesta], summary="Ver mis emprendimientos"
)
def listar_mis_emprendimientos(usuario: SoloEmprendedor, servicio: ServicioEmprendimientosDep):
    return servicio.listar_mios(usuario)


@router.post(
    "/{emprendimiento_id}/productos",
    status_code=status.HTTP_201_CREATED,
    response_model=ProductoRespuesta,
    summary="Agregar un producto a mi emprendimiento",
)
def agregar_producto(
    emprendimiento_id: int,
    datos: ProductoEntrada,
    usuario: SoloEmprendedor,
    servicio: ServicioEmprendimientosDep,
):
    return servicio.agregar_producto(emprendimiento_id, datos, usuario)


@router.put(
    RUTA_PRODUCTO,
    response_model=ProductoRespuesta,
    summary="Editar un producto de mi emprendimiento",
)
def editar_producto(
    emprendimiento_id: int,
    producto_id: int,
    datos: ProductoEntrada,
    usuario: SoloEmprendedor,
    servicio: ServicioEmprendimientosDep,
):
    return servicio.editar_producto(emprendimiento_id, producto_id, datos, usuario)


@router.delete(
    RUTA_PRODUCTO,
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Quitar un producto de mi emprendimiento",
)
def quitar_producto(
    emprendimiento_id: int,
    producto_id: int,
    usuario: SoloEmprendedor,
    servicio: ServicioEmprendimientosDep,
) -> None:
    servicio.quitar_producto(emprendimiento_id, producto_id, usuario)


@router.post(
    "/{emprendimiento_id}/requisitos",
    status_code=status.HTTP_201_CREATED,
    response_model=PresentacionRespuesta,
    summary="Presentar un requisito",
)
def presentar_requisito(
    emprendimiento_id: int,
    datos: PresentacionCrear,
    usuario: SoloEmprendedor,
    servicio: ServicioEmprendimientosDep,
):
    return servicio.presentar_requisito(emprendimiento_id, datos, usuario)


@router.put(
    RUTA_REQUISITO,
    response_model=list[PresentacionRespuesta],
    summary="Volver a presentar un requisito observado",
)
def volver_a_presentar_requisito(
    emprendimiento_id: int,
    requisito_id: int,
    datos: PresentacionCrear,
    usuario: SoloEmprendedor,
    servicio: ServicioEmprendimientosDep,
):
    emprendimiento = servicio.volver_a_presentar_requisito(
        emprendimiento_id, requisito_id, datos.comentario, usuario
    )
    return emprendimiento.presentaciones


# ---------- Lectura ----------


@router.get(
    "/{emprendimiento_id}",
    response_model=EmprendimientoRespuesta,
    summary="Ver un emprendimiento (su dueño o un organizador)",
)
def ver_emprendimiento(
    emprendimiento_id: int, usuario: UsuarioActual, servicio: ServicioEmprendimientosDep
):
    return servicio.obtener_visible(emprendimiento_id, usuario)


@router.get(
    "/{emprendimiento_id}/requisitos",
    response_model=list[PresentacionRespuesta],
    summary="Ver los requisitos presentados (su dueño o un organizador)",
)
def ver_requisitos_presentados(
    emprendimiento_id: int, usuario: UsuarioActual, servicio: ServicioEmprendimientosDep
):
    return servicio.obtener_visible(emprendimiento_id, usuario).presentaciones


@router.get(
    "/{emprendimiento_id}/postulaciones",
    response_model=list[PostulacionRespuesta],
    summary="Ver las postulaciones a ferias de un emprendimiento (su dueño o un organizador)",
)
def ver_postulaciones(
    emprendimiento_id: int, usuario: UsuarioActual, servicio: ServicioEmprendimientosDep
):
    return servicio.obtener_visible(emprendimiento_id, usuario).participaciones


@router.get(
    "/{emprendimiento_id}/productos",
    response_model=list[ProductoRespuesta],
    summary="Ver los productos de un emprendimiento",
)
def listar_productos(
    emprendimiento_id: int, _: UsuarioActual, servicio: ServicioEmprendimientosDep
):
    return servicio.listar_productos(emprendimiento_id)


# ---------- Organizador: revisión de requisitos ----------


@router.get(
    "",
    response_model=list[EmprendimientoRespuesta],
    summary="Listar todos los emprendimientos (organizador)",
)
def listar_emprendimientos(_: SoloOrganizador, servicio: ServicioEmprendimientosDep):
    return servicio.listar()


@router.post(
    RUTA_REQUISITO + "/validar",
    response_model=list[PresentacionRespuesta],
    summary="Validar un requisito presentado (organizador)",
)
def validar_requisito(
    emprendimiento_id: int,
    requisito_id: int,
    _: SoloOrganizador,
    servicio: ServicioEmprendimientosDep,
):
    return servicio.validar_requisito(emprendimiento_id, requisito_id).presentaciones


@router.post(
    RUTA_REQUISITO + "/observar",
    response_model=list[PresentacionRespuesta],
    summary="Observar un requisito presentado, indicando qué corregir (organizador)",
)
def observar_requisito(
    emprendimiento_id: int,
    requisito_id: int,
    datos: MotivoEntrada,
    _: SoloOrganizador,
    servicio: ServicioEmprendimientosDep,
):
    emprendimiento = servicio.observar_requisito(emprendimiento_id, requisito_id, datos.motivo)
    return emprendimiento.presentaciones
