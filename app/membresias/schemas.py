from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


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
    precio: Decimal | None = Field(default=None, ge=0, max_digits=10, decimal_places=2,
                                   allow_inf_nan=False,
                                   description="Omitir conserva el precio; null no está permitido.")

    @field_validator("precio")
    @classmethod
    def precio_no_nulo(cls, valor: Decimal | None) -> Decimal:
        if valor is None:
            raise ValueError("El precio no puede ser nulo; omítelo para conservarlo")
        return valor

    @model_validator(mode="after")
    def validar_fechas(self) -> "MembresiaUpdate":
        if self.fecha_fin < self.fecha_inicio:
            raise ValueError("La fecha final no puede ser anterior a la inicial")
        return self


class MembresiaCancelar(BaseModel):
    model_config = ConfigDict(extra="forbid")

    fecha_cancelacion: date
