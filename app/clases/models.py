from datetime import time

from sqlalchemy import ForeignKey, Identity, String, Text, text, true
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


class Clase(Base):
    __tablename__ = "clases"

    id: Mapped[int] = mapped_column(Identity(always=True), primary_key=True)
    entrenador_id: Mapped[int] = mapped_column(ForeignKey("gofit.entrenadores.id", ondelete="RESTRICT"))
    nombre: Mapped[str] = mapped_column(String(100))
    descripcion: Mapped[str | None] = mapped_column(Text)
    dia_semana: Mapped[int]
    hora: Mapped[time]
    duracion_minutos: Mapped[int] = mapped_column(server_default=text("60"))
    aforo_maximo: Mapped[int]
    activa: Mapped[bool] = mapped_column(server_default=true())