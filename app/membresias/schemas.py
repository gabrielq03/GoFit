from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, model_validator


class MembresiaResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    socio_id: int
    fecha_inicio: date
    fecha_fin: date
    precio: Decimal
    cancelada: bool
    fecha_cancelacion: date | None
    estado: Literal["vigente", "futura", "vencida", "cancelada"]
    vigente: bool


class MembresiaUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    fecha_inicio: date
    fecha_fin: date

    @model_validator(mode="after")
    def validar_fechas(self) -> "MembresiaUpdate":
        if self.fecha_fin < self.fecha_inicio:
            raise ValueError("La fecha final no puede ser anterior a la inicial")
        return self


class MembresiaCancelar(BaseModel):
    model_config = ConfigDict(extra="forbid")

    fecha_cancelacion: date
