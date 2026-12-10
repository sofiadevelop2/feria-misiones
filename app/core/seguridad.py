"""Contraseñas (bcrypt) y tokens de acceso (JWT). RNF-04."""

from datetime import UTC, datetime, timedelta

import bcrypt
import jwt

from app.core.config import settings
from app.dominio.errores import NoAutenticadoError

# bcrypt solo usa los primeros 72 bytes de la contraseña: más largo se rechaza en el esquema.
LARGO_MAXIMO_PASSWORD_BYTES = 72


def hashear_password(password: str) -> str:
    """Devuelve el hash con una sal aleatoria. Nunca se guarda la contraseña en texto plano."""
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verificar_password(password: str, password_hash: str) -> bool:
    return bcrypt.checkpw(password.encode(), password_hash.encode())


def crear_token_de_acceso(usuario_id: int, rol: str) -> str:
    vencimiento = datetime.now(UTC) + timedelta(minutes=settings.jwt_expire_minutes)
    contenido = {"sub": str(usuario_id), "rol": rol, "exp": vencimiento}
    return jwt.encode(contenido, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def leer_usuario_id_del_token(token: str) -> int:
    """Valida la firma y el vencimiento del token y devuelve el id del usuario."""
    try:
        contenido = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
        return int(contenido["sub"])
    except (jwt.PyJWTError, KeyError, ValueError) as error:
        raise NoAutenticadoError("Token inválido o vencido") from error
