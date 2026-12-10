"""Rate limiting con slowapi (RNF-05): limita la cantidad de pedidos por IP."""

from fastapi import FastAPI
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from app.core.config import settings

limitador = Limiter(key_func=get_remote_address)

LIMITE_AUTENTICACION = settings.limite_autenticacion


def registrar_limitador(app: FastAPI) -> None:
    """Cuando se supera el límite, slowapi responde 429 Too Many Requests."""
    app.state.limiter = limitador
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
