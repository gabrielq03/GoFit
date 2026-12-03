from datetime import date
from typing import Annotated, Any

from pydantic import BaseModel, ConfigDict, EmailStr, Field, StringConstraints

Nombre = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]

class SocioCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    nombre: Nombre
    apellidos: Nombre
    email: EmailStr = Field(max_length=150)
    telefono: str | None = Field(default=None, max_length=20)


class SocioResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    nombre: str
    apellidos: str
    email: str
    telefono: str | None
    fecha_alta: date
    activo: bool

class SocioUpdate(SocioCreate):
    # En el PUT exigimos el campo para evitar borrar el teléfono por omisión.
    telefono: str | None = Field(max_length=20)
    
class ErrorResponse(BaseModel):
    detail: str


class ValidationErrorResponse(BaseModel):
    detail: list[dict[str, Any]]

