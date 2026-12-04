from datetime import date
from decimal import Decimal

from sqlalchemy import ForeignKey, Identity, Numeric, false
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Membresia(Base):
    __tablename__ = "membresias"

    id: Mapped[int] = mapped_column(Identity(), primary_key=True)
    socio_id: Mapped[int] = mapped_column(ForeignKey("gofit.socios.id", ondelete="RESTRICT"))
    fecha_inicio: Mapped[date]
    fecha_fin: Mapped[date]
    precio: Mapped[Decimal] = mapped_column(Numeric(10, 2))
    cancelada: Mapped[bool] = mapped_column(server_default=false())
    fecha_cancelacion: Mapped[date | None]
