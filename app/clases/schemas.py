from datetime import time, timedelta
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator, model_validator


MAX_ENTERO_POSTGRES = 2_147_483_647

HORA_APERTURA = time(8, 0)
HORA_CIERRE = time(22, 0)

NombreClase = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
EstadoClase = Literal["activa", "inactiva", "todas"]

def time_to_timedelta(hora: time) -> timedelta:
    return timedelta(
        hours=hora.hour,
        minutes=hora.minute,
        seconds=hora.second,
        microseconds=hora.microsecond,
    )

class ClaseReprogramacion(BaseModel):

    # dia_semana, hora, duracion minutos 

    model_config = ConfigDict(extra="forbid")

    dia_semana: int = Field(
        strict=True, ge=1, le=7,
        description="1 es lunes y 7 es domingo."
    )

    hora: time = Field(
        description="Hora local del gimnasio, sin zona horaria. Horario de 08:00 a 22:00.",
        examples=["18:00"],
    )

    duracion_minutos: int = Field(strict=True, gt=0, le=240)

    @field_validator("hora", mode="before")
    @classmethod
    def validar_formato_hora(cls, valor: object) -> object:
        if not isinstance(valor, (str, time)):
            raise ValueError("Indica la hora local en formato HH:MM o HH:MM:SS")
        return valor

    @model_validator(mode="after")
    def validar_horario(self) -> "ClaseReprogramacion":
        if self.hora.tzinfo is not None:
            raise ValueError("Indica la hora local sin zona horaria")

        fin = time_to_timedelta(self.hora) + timedelta(
            minutes=self.duracion_minutos
        )

        if self.hora < HORA_APERTURA or fin > time_to_timedelta(HORA_CIERRE):
            raise ValueError(
                "La clase debe quedar dentro del horario del gimnasio de 08:00 a 22:00"
            )

        return self

class ClaseCreate(ClaseReprogramacion):
    nombre: NombreClase
    entrenador_id: int = Field(strict=True, gt=0, le=MAX_ENTERO_POSTGRES)
    aforo_maximo: int = Field(strict=True, gt=0, le=MAX_ENTERO_POSTGRES)
    descripcion: str | None = None

    duracion_minutos: int = Field(default=60, strict=True, gt=0, le=240)

class ClaseResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    nombre: str
    entrenador_id: int
    dia_semana: int
    hora: time
    duracion_minutos: int
    aforo_maximo: int
    descripcion: str | None
    activa: bool

class EntrenadorResumenResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    nombre: str
    apellidos: str

class ClaseDetalleResponse(ClaseResponse):
    entrenador: EntrenadorResumenResponse

class ClaseReasignacion(BaseModel):
    model_config = ConfigDict(extra="forbid")

    entrenador_id: int = Field(strict=True, gt=0, le=MAX_ENTERO_POSTGRES)

class ClaseCambioAforo(BaseModel):
    model_config = ConfigDict(extra="forbid")

    aforo_maximo: int = Field(strict=True, gt=0, le=MAX_ENTERO_POSTGRES)

class ClaseCambioResponse(BaseModel):
    clase: ClaseDetalleResponse
    reservas_canceladas: int