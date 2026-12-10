from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base

if TYPE_CHECKING:
    from app.models.emprendimiento import Emprendimiento


class Producto(Base):
    __tablename__ = "productos"

    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(100))
    descripcion: Mapped[str | None] = mapped_column(Text)
    precio: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    emprendimiento_id: Mapped[int] = mapped_column(
        ForeignKey("emprendimientos.id", ondelete="CASCADE")
    )

    emprendimiento: Mapped["Emprendimiento"] = relationship(back_populates="productos")

    def actualizar(self, nombre: str, descripcion: str | None, precio: Decimal) -> None:
        self.nombre = nombre
        self.descripcion = descripcion
        self.precio = precio
