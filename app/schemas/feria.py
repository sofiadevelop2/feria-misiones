from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models import EstadoFeria, EstadoParticipacion


class FeriaEntrada(BaseModel):
    nombre: str = Field(min_length=3, max_length=100)
    lugar: str = Field(min_length=3, max_length=120, examples=["Costanera de Posadas"])
    fecha: date
    cupo_puestos: int = Field(gt=0, le=1000)


class FeriaRespuesta(FeriaEntrada):
    model_config = ConfigDict(from_attributes=True)

    id: int
    estado: EstadoFeria
    organizador_id: int
    puestos_ocupados: int


class PostulacionCrear(BaseModel):
    emprendimiento_id: int


class PostulacionRespuesta(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    feria_id: int
    emprendimiento_id: int
    estado: EstadoParticipacion
    fecha_solicitud: datetime


class ResultadoBaja(BaseModel):
    """Al dar de baja, se informa también quién subió de la lista de espera (si alguien subió)."""

    baja: PostulacionRespuesta
    promovida_desde_lista_de_espera: PostulacionRespuesta | None
