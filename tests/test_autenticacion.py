"""Tests del servicio de autenticación con un repositorio en memoria (sin base de datos)."""

import pytest

from app.core.seguridad import leer_usuario_id_del_token
from app.dominio.errores import ConflictoError, NoAutenticadoError, PermisoDenegadoError
from app.models import Rol, Usuario
from app.schemas.usuario import UsuarioRegistro
from app.servicios.autenticacion import ServicioAutenticacion


class RepositorioUsuariosEnMemoria:
    """Cumple el mismo contrato que RepositorioUsuariosSQL, pero guarda en una lista."""

    def __init__(self) -> None:
        self.usuarios: list[Usuario] = []

    def buscar_por_id(self, usuario_id: int) -> Usuario | None:
        return next((u for u in self.usuarios if u.id == usuario_id), None)

    def buscar_por_email(self, email: str) -> Usuario | None:
        return next((u for u in self.usuarios if u.email == email.lower()), None)

    def agregar(self, usuario: Usuario) -> Usuario:
        usuario.id = len(self.usuarios) + 1
        self.usuarios.append(usuario)
        return usuario


@pytest.fixture
def servicio() -> ServicioAutenticacion:
    return ServicioAutenticacion(RepositorioUsuariosEnMemoria())


def datos_ana(**cambios) -> UsuarioRegistro:
    datos = {"nombre": "Ana", "email": "Ana@Mail.com", "password": "clave-segura"}
    return UsuarioRegistro(**(datos | cambios))


def test_registro_crea_emprendedor_con_password_hasheada(servicio):
    usuario = servicio.registrar_emprendedor(datos_ana())

    assert usuario.rol == Rol.EMPRENDEDOR
    assert usuario.email == "ana@mail.com"
    assert usuario.password_hash != "clave-segura"
    assert usuario.password_hash.startswith("$2b$")  # formato bcrypt


def test_no_se_registra_dos_veces_el_mismo_email(servicio):
    servicio.registrar_emprendedor(datos_ana())

    with pytest.raises(ConflictoError):
        servicio.registrar_emprendedor(datos_ana(email="ANA@mail.com"))


def test_login_correcto_devuelve_token_del_usuario(servicio):
    usuario = servicio.registrar_emprendedor(datos_ana())

    token = servicio.iniciar_sesion("ana@mail.com", "clave-segura")

    assert leer_usuario_id_del_token(token) == usuario.id


@pytest.mark.parametrize(
    ("email", "password"),
    [("ana@mail.com", "clave-incorrecta"), ("nadie@mail.com", "clave-segura")],
)
def test_login_incorrecto_da_el_mismo_error_sin_revelar_que_fallo(servicio, email, password):
    servicio.registrar_emprendedor(datos_ana())

    with pytest.raises(NoAutenticadoError, match="Email o contraseña incorrectos"):
        servicio.iniciar_sesion(email, password)


def test_usuario_desactivado_no_puede_iniciar_sesion(servicio):
    usuario = servicio.registrar_emprendedor(datos_ana())
    usuario.activo = False

    with pytest.raises(PermisoDenegadoError, match="desactivada"):
        servicio.iniciar_sesion("ana@mail.com", "clave-segura")


def test_token_adulterado_es_rechazado(servicio):
    servicio.registrar_emprendedor(datos_ana())
    token = servicio.iniciar_sesion("ana@mail.com", "clave-segura")

    with pytest.raises(NoAutenticadoError):
        leer_usuario_id_del_token(token[:-2] + "xx")


def test_password_corta_es_rechazada_por_el_esquema():
    with pytest.raises(ValueError, match="at least 8"):
        datos_ana(password="corta")
