from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from app.models import EstadoPresentacion


class EmprendimientoEntrada(BaseModel):
    nombre: str = Field(min_length=3, max_length=100)
    rubro: str = Field(min_length=3, max_length=60, examples=["Yerba mate"])
    descripcion: str | None = Field(default=None, max_length=1000)
    localidad: str = Field(min_length=3, max_length=80, examples=["Oberá"])


class EmprendimientoRespuesta(EmprendimientoEntrada):
    model_config = ConfigDict(from_attributes=True)

    id: int
    usuario_id: int


class MotivoEntrada(BaseModel):
    """Se usa para observar un requisito presentado."""

    motivo: str = Field(min_length=5, max_length=500)


# ---------- Productos ----------


class ProductoEntrada(BaseModel):
    nombre: str = Field(min_length=2, max_length=100)
    descripcion: str | None = Field(default=None, max_length=500)
    precio: Decimal = Field(ge=0, max_digits=10, decimal_places=2)


class ProductoRespuesta(ProductoEntrada):
    model_config = ConfigDict(from_attributes=True)

    id: int
    emprendimiento_id: int


# ---------- Requisitos presentados ----------


class PresentacionCrear(BaseModel):
    requisito_id: int
    comentario: str | None = Field(
        default=None, max_length=500, examples=["Constancia de monotributo categoría A"]
    )


class PresentacionRespuesta(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    requisito_id: int
    estado: EstadoPresentacion
    comentario: str | None
    observacion: str | None
