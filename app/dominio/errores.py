"""Errores del dominio.

Las reglas de negocio lanzan estos errores sin saber nada de HTTP.
Un único manejador (app/core/manejo_errores.py) los traduce a códigos de estado.
Así el dominio no depende del framework (principio de inversión de dependencias).
"""


class DominioError(Exception):
    """Base de todos los errores de negocio."""

    def __init__(self, mensaje: str) -> None:
        super().__init__(mensaje)
        self.mensaje = mensaje


class RecursoNoEncontradoError(DominioError):
    """El recurso pedido no existe (404)."""


class ConflictoError(DominioError):
    """El recurso ya existe o choca con otro (409)."""


class NoAutenticadoError(DominioError):
    """Falta el token, es inválido, o las credenciales son incorrectas (401)."""


class PermisoDenegadoError(DominioError):
    """El usuario no tiene permiso para esta acción (403)."""


class ReglaDeNegocioVioladaError(DominioError):
    """La acción no está permitida por una regla del negocio (409)."""
