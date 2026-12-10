"""Contratos de entrada y salida de usuarios y autenticación."""

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.core.seguridad import LARGO_MAXIMO_PASSWORD_BYTES
from app.models.enums import Rol


class UsuarioRegistro(BaseModel):
    nombre: str = Field(min_length=2, max_length=100)
    email: EmailStr
    password: str = Field(min_length=8)

    @field_validator("password")
    @classmethod
    def validar_largo_para_bcrypt(cls, password: str) -> str:
        if len(password.encode()) > LARGO_MAXIMO_PASSWORD_BYTES:
            raise ValueError("La contraseña es demasiado larga")
        return password


class UsuarioRespuesta(BaseModel):
    """Nunca incluye password_hash."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    nombre: str
    email: EmailStr
    rol: Rol


class TokenRespuesta(BaseModel):
    access_token: str
    token_type: str = "bearer"
