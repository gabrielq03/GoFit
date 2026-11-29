from datetime import date

from sqlalchemy import Identity, String, func, true
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Socio(Base):
    __tablename__ = "socios"

    id: Mapped[int] = mapped_column(Identity(always=True), primary_key=True)
    nombre: Mapped[str] = mapped_column(String(100))
    apellidos: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(150), unique=True)
    telefono: Mapped[str | None] = mapped_column(String(20))
    fecha_alta: Mapped[date] = mapped_column(server_default=func.current_date())
    activo: Mapped[bool] = mapped_column(server_default=true())