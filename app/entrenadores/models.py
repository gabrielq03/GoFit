from sqlalchemy import Identity, String, true
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Entrenador(Base):
    __tablename__ = "entrenadores"

    id: Mapped[int] = mapped_column(Identity(always=True), primary_key=True)
    nombre: Mapped[str] = mapped_column(String(100))
    apellidos: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(150), unique=True)
    especialidad: Mapped[str | None] = mapped_column(String(100))
    activo: Mapped[bool] = mapped_column(server_default=true())
