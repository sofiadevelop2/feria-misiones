"""Conexión a PostgreSQL con SQLAlchemy."""

from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import settings

engine = create_engine(settings.database_url)
SessionLocal = sessionmaker(bind=engine, autoflush=False)


class Base(DeclarativeBase):
    """Clase base de todos los modelos. Alembic lee Base.metadata."""


def get_db() -> Generator[Session, None, None]:
    """Dependencia de FastAPI: abre una sesión por pedido y la cierra al final."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
