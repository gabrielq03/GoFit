from datetime import date, datetime

from sqlalchemy import DateTime, ForeignKey, Identity, UniqueConstraint, false, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Inscripcion(Base):
    __tablename__ = "inscripciones"
    __table_args__ = (UniqueConstraint("socio_id", "clase_id", "fecha_clase", name="uq_inscripcion"),)

    id: Mapped[int] = mapped_column(Identity(always=True), primary_key=True)
    socio_id: Mapped[int] = mapped_column(ForeignKey("gofit.socios.id", ondelete="RESTRICT"))
    clase_id: Mapped[int] = mapped_column(ForeignKey("gofit.clases.id", ondelete="RESTRICT"))
    fecha_clase: Mapped[date]
    fecha_inscripcion: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    cancelada: Mapped[bool] = mapped_column(server_default=false())
