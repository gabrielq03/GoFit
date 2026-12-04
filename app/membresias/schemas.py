from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict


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
