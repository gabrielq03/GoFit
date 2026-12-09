from typing import Annotated

from pydantic import BaseModel, ConfigDict, EmailStr, Field, StringConstraints

Nombre = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]

class EntrenadorCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    nombre: Nombre
    apellidos: Nombre
    email: EmailStr = Field(max_length=150)
    especialidad: str | None = Field(default=None, max_length=100)

class EntrenadorUpdate(EntrenadorCreate):
    """Datos editables de la ficha. Omitir especialidad la deja vacía."""
    
class EntrenadorResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    nombre: str
    apellidos: str
    email: str
    especialidad: str | None
    activo: bool

