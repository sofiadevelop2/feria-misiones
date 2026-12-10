"""Dependencias compartidas por las rutas: sesión de base, usuario actual, roles y servicios.

Las rutas las piden con Annotated, por ejemplo `usuario: UsuarioActual`, y FastAPI
se encarga de construirlas. Así cada ruta queda corta y sin repetir código.
"""

from collections.abc import Callable
from typing import Annotated

from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.seguridad import leer_usuario_id_del_token
from app.dominio.errores import NoAutenticadoError, PermisoDenegadoError
from app.models import Rol, Usuario
from app.repositorios.emprendimientos import RepositorioEmprendimientosSQL
from app.repositorios.ferias import RepositorioFeriasSQL, RepositorioParticipacionesSQL
from app.repositorios.requisitos import RepositorioRequisitosSQL
from app.repositorios.usuarios import RepositorioUsuariosSQL
from app.servicios.autenticacion import ServicioAutenticacion
from app.servicios.emprendimientos import ServicioEmprendimientos
from app.servicios.ferias import ServicioFerias
from app.servicios.requisitos import ServicioRequisitos

# Le indica a /docs dónde se obtiene el token (botón "Authorize")
esquema_oauth2 = OAuth2PasswordBearer(tokenUrl="/auth/login")

SesionDB = Annotated[Session, Depends(get_db)]


# ---------- Servicios ----------


def obtener_servicio_autenticacion(db: SesionDB) -> ServicioAutenticacion:
    return ServicioAutenticacion(RepositorioUsuariosSQL(db))


def obtener_servicio_requisitos(db: SesionDB) -> ServicioRequisitos:
    return ServicioRequisitos(RepositorioRequisitosSQL(db))


def obtener_servicio_emprendimientos(db: SesionDB) -> ServicioEmprendimientos:
    return ServicioEmprendimientos(RepositorioEmprendimientosSQL(db), RepositorioRequisitosSQL(db))


def obtener_servicio_ferias(db: SesionDB) -> ServicioFerias:
    return ServicioFerias(
        RepositorioFeriasSQL(db),
        RepositorioParticipacionesSQL(db),
        RepositorioEmprendimientosSQL(db),
        RepositorioRequisitosSQL(db),
    )


ServicioAutenticacionDep = Annotated[ServicioAutenticacion, Depends(obtener_servicio_autenticacion)]
ServicioRequisitosDep = Annotated[ServicioRequisitos, Depends(obtener_servicio_requisitos)]
ServicioEmprendimientosDep = Annotated[
    ServicioEmprendimientos, Depends(obtener_servicio_emprendimientos)
]
ServicioFeriasDep = Annotated[ServicioFerias, Depends(obtener_servicio_ferias)]


# ---------- Usuario actual y roles ----------


def obtener_usuario_actual(token: Annotated[str, Depends(esquema_oauth2)], db: SesionDB) -> Usuario:
    usuario = RepositorioUsuariosSQL(db).buscar_por_id(leer_usuario_id_del_token(token))
    if usuario is None or not usuario.activo:
        raise NoAutenticadoError("El usuario del token no existe o está desactivado")
    return usuario


UsuarioActual = Annotated[Usuario, Depends(obtener_usuario_actual)]


def requerir_rol(rol: Rol) -> Callable[[Usuario], Usuario]:
    """Crea una dependencia que deja pasar solo a usuarios con ese rol (RNF-03)."""

    def verificar_rol(usuario: UsuarioActual) -> Usuario:
        if usuario.rol != rol:
            raise PermisoDenegadoError(f"Esta acción es solo para el rol '{rol.value}'")
        return usuario

    return verificar_rol


SoloOrganizador = Annotated[Usuario, Depends(requerir_rol(Rol.ORGANIZADOR))]
SoloEmprendedor = Annotated[Usuario, Depends(requerir_rol(Rol.EMPRENDEDOR))]
