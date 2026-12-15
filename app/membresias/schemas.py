from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class MembresiaCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    socio_id: int = Field(gt=0)
    fecha_inicio: date
    fecha_fin: date
    precio: Decimal = Field(ge=0, max_digits=10, decimal_places=2)

    @model_validator(mode="after")
    def comprobar_fechas(self) -> "MembresiaCreate":
        if self.fecha_fin < self.fecha_inicio:
            raise ValueError("La fecha de fin no puede ser anterior a la de inicio")
        return self


class MembresiaResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    socio_id: int
    fecha_inicio: date
    fecha_fin: date
    precio: Decimal
    cancelada: bool
    estado: Literal["vigente", "futura", "vencida", "cancelada"]
    vigente: bool