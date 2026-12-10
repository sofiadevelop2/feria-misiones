from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, String, func, true
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.models.enums import Rol, columna_enum

if TYPE_CHECKING:
    from app.models.emprendimiento import Emprendimiento
    from app.models.feria import Feria


class Usuario(Base):
    __tablename__ = "usuarios"

    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(120), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    rol: Mapped[Rol] = mapped_column(columna_enum(Rol, "rol"))
    activo: Mapped[bool] = mapped_column(default=True, server_default=true())
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    emprendimientos: Mapped[list["Emprendimiento"]] = relationship(
        back_populates="usuario", cascade="all, delete-orphan"
    )
    ferias_organizadas: Mapped[list["Feria"]] = relationship(back_populates="organizador")

    def __init__(self, **campos: object) -> None:
        # El default de la columna recién se aplica al guardar en la base;
        # así el objeto ya nace activo.
        campos.setdefault("activo", True)
        super().__init__(**campos)

    @property
    def es_organizador(self) -> bool:
        return self.rol == Rol.ORGANIZADOR

    @property
    def es_emprendedor(self) -> bool:
        return self.rol == Rol.EMPRENDEDOR
