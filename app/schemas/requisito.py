from pydantic import BaseModel, ConfigDict, Field


class RequisitoEntrada(BaseModel):
    nombre: str = Field(min_length=3, max_length=100)
    descripcion: str | None = Field(default=None, max_length=500)


class RequisitoRespuesta(RequisitoEntrada):
    model_config = ConfigDict(from_attributes=True)

    id: int
