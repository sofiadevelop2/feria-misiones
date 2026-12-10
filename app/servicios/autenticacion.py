"""Casos de uso de autenticación: registrarse e iniciar sesión."""

import logging

from app.core.seguridad import crear_token_de_acceso, hashear_password, verificar_password
from app.dominio.errores import ConflictoError, NoAutenticadoError, PermisoDenegadoError
from app.models import Rol, Usuario
from app.repositorios.usuarios import RepositorioUsuarios
from app.schemas.usuario import UsuarioRegistro

logger = logging.getLogger(__name__)

# Mismo mensaje si falla el email o la contraseña: así no se revela qué emails existen.
MENSAJE_CREDENCIALES_INVALIDAS = "Email o contraseña incorrectos"


class ServicioAutenticacion:
    def __init__(self, usuarios: RepositorioUsuarios) -> None:
        self._usuarios = usuarios

    def registrar_emprendedor(self, datos: UsuarioRegistro) -> Usuario:
        """El registro público siempre crea emprendedores: nadie se autoasigna organizador."""
        return self._crear_usuario(datos.nombre, datos.email, datos.password, Rol.EMPRENDEDOR)

    def crear_organizador(self, nombre: str, email: str, password: str) -> Usuario:
        return self._crear_usuario(nombre, email, password, Rol.ORGANIZADOR)

    def iniciar_sesion(self, email: str, password: str) -> str:
        usuario = self._usuarios.buscar_por_email(email)
        if usuario is None or not verificar_password(password, usuario.password_hash):
            logger.warning("Intento de inicio de sesión fallido para %s", email)
            raise NoAutenticadoError(MENSAJE_CREDENCIALES_INVALIDAS)
        if not usuario.activo:
            # Recién acá se informa, cuando ya demostró saber la contraseña.
            raise PermisoDenegadoError("Tu cuenta está desactivada")
        logger.info("Inicio de sesión de usuario %s", usuario.id)
        return crear_token_de_acceso(usuario.id, usuario.rol.value)

    def _crear_usuario(self, nombre: str, email: str, password: str, rol: Rol) -> Usuario:
        email_normalizado = email.lower()
        if self._usuarios.buscar_por_email(email_normalizado) is not None:
            raise ConflictoError("Ya existe un usuario con ese email")
        usuario = Usuario(
            nombre=nombre,
            email=email_normalizado,
            password_hash=hashear_password(password),
            rol=rol,
        )
        creado = self._usuarios.agregar(usuario)
        logger.info("Usuario %s creado con rol %s", creado.id, rol.value)
        return creado
