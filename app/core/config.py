"""Configuración leída de variables de entorno (RNF-06)."""

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Cada atributo se busca en las variables de entorno o en el archivo .env."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str
    # Mínimo 32 caracteres: una clave corta permite falsificar tokens (RFC 7518)
    jwt_secret: str = Field(min_length=32)
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60

    # Límite de pedidos a /auth/login y /auth/registro por IP (RNF-05)
    limite_autenticacion: str = "5/minute"

    # Organizador que se crea al levantar el sistema (los registros públicos son emprendedores)
    organizador_inicial_email: str = "organizador@feriamisiones.com"
    organizador_inicial_password: str


settings = Settings()
