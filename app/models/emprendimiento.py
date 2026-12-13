from collections.abc import Iterable
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base
from app.dominio.errores import (
    ConflictoError,
    RecursoNoEncontradoError,
    ReglaDeNegocioVioladaError,
)
from app.models.producto import Producto
from app.models.requisito import PresentacionRequisito, Requisito

if TYPE_CHECKING:
    from app.models.participacion import Participacion
    from app.models.usuario import Usuario


class Emprendimiento(Base):
    __tablename__ = "emprendimientos"

    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(100))
    rubro: Mapped[str] = mapped_column(String(60))
    descripcion: Mapped[str | None] = mapped_column(Text)
    localidad: Mapped[str] = mapped_column(String(80))
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id", ondelete="CASCADE"))

    usuario: Mapped["Usuario"] = relationship(back_populates="emprendimientos")
    productos: Mapped[list["Producto"]] = relationship(
        back_populates="emprendimiento", cascade="all, delete-orphan", order_by="Producto.id"
    )
    presentaciones: Mapped[list["PresentacionRequisito"]] = relationship(
        back_populates="emprendimiento", cascade="all, delete-orphan"
    )
    participaciones: Mapped[list["Participacion"]] = relationship(
        back_populates="emprendimiento", cascade="all, delete-orphan"
    )

    # ---------- Consultas ----------

    def pertenece_a(self, usuario_id: int) -> bool:
        return self.usuario_id == usuario_id

    def verificar_que_pertenece_a(self, usuario_id: int) -> None:
        if not self.pertenece_a(usuario_id):
            # 404 y no 403: para quien no es el dueño, el recurso no existe.
            # Mismo mensaje que el repositorio, así no se puede averiguar qué ids existen.
            raise RecursoNoEncontradoError(f"El emprendimiento con id {self.id} no existe")

    def requisitos_sin_validar(self, catalogo: Iterable[Requisito]) -> list[Requisito]:
        """Requisitos del catálogo que este emprendimiento todavía no tiene validados."""
        validados = {p.requisito_id for p in self.presentaciones if p.esta_validada}
        return [requisito for requisito in catalogo if requisito.id not in validados]

    def verificar_requisitos_validados(self, catalogo: Iterable[Requisito]) -> None:
        """Lanza un error que dice qué falta si no tiene todos los requisitos validados."""
        faltantes = self.requisitos_sin_validar(catalogo)
        if faltantes:
            nombres = ", ".join(requisito.nombre for requisito in faltantes)
            raise ReglaDeNegocioVioladaError(
                f"'{self.nombre}' todavía no tiene validados estos requisitos: {nombres}"
            )

    # ---------- Datos propios ----------

    def actualizar(self, nombre: str, rubro: str, descripcion: str | None, localidad: str) -> None:
        self.nombre = nombre
        self.rubro = rubro
        self.descripcion = descripcion
        self.localidad = localidad

    # ---------- Productos ----------

    def agregar_producto(self, nombre: str, descripcion: str | None, precio: Decimal) -> Producto:
        producto = Producto(nombre=nombre, descripcion=descripcion, precio=precio)
        self.productos.append(producto)
        return producto

    def obtener_producto(self, producto_id: int) -> Producto:
        producto = next((p for p in self.productos if p.id == producto_id), None)
        if producto is None:
            raise RecursoNoEncontradoError("Ese producto no es de este emprendimiento")
        return producto

    def quitar_producto(self, producto_id: int) -> None:
        self.productos.remove(self.obtener_producto(producto_id))

    # ---------- Requisitos ----------

    def presentar_requisito(
        self, requisito: Requisito, comentario: str | None = None
    ) -> PresentacionRequisito:
        if self._buscar_presentacion(requisito.id) is not None:
            raise ConflictoError(f"El requisito '{requisito.nombre}' ya fue presentado")
        presentacion = PresentacionRequisito(
            requisito=requisito, requisito_id=requisito.id, comentario=comentario
        )
        self.presentaciones.append(presentacion)
        return presentacion

    def volver_a_presentar_requisito(self, requisito_id: int, comentario: str | None) -> None:
        self._obtener_presentacion(requisito_id).volver_a_presentar(comentario)

    def validar_requisito(self, requisito_id: int) -> None:
        self._obtener_presentacion(requisito_id).validar()

    def observar_requisito(self, requisito_id: int, motivo: str) -> None:
        self._obtener_presentacion(requisito_id).observar(motivo)

    # ---------- Privados ----------

    def _buscar_presentacion(self, requisito_id: int) -> PresentacionRequisito | None:
        return next((p for p in self.presentaciones if p.requisito_id == requisito_id), None)

    def _obtener_presentacion(self, requisito_id: int) -> PresentacionRequisito:
        presentacion = self._buscar_presentacion(requisito_id)
        if presentacion is None:
            raise RecursoNoEncontradoError("Este emprendimiento no presentó ese requisito")
        return presentacion
