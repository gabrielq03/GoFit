from datetime import date

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.membresias.models import Membresia
from app.membresias.schemas import MembresiaCreate, MembresiaResponse
from app.socios.models import Socio


class NoEncontradoError(Exception):
    pass


def fecha_actual() -> date:
    """Punto único del reloj; FastAPI permite sustituirlo en las pruebas."""
    return date.today()


def fin_efectivo(membresia: Membresia) -> date | None:
    return None if membresia.cancelada else membresia.fecha_fin


def cubre_fecha(membresia: Membresia, fecha: date) -> bool:
    fin = fin_efectivo(membresia)
    return fin is not None and membresia.fecha_inicio <= fecha <= fin


def estado_membresia(membresia: Membresia, hoy: date) -> str:
    if membresia.cancelada:
        return "cancelada"
    if hoy < membresia.fecha_inicio:
        return "futura"
    return "vigente" if cubre_fecha(membresia, hoy) else "vencida"


def respuesta_membresia(membresia: Membresia, hoy: date) -> MembresiaResponse:
    return MembresiaResponse(
        id=membresia.id, socio_id=membresia.socio_id,
        fecha_inicio=membresia.fecha_inicio, fecha_fin=membresia.fecha_fin,
        precio=membresia.precio, cancelada=membresia.cancelada,
        estado=estado_membresia(membresia, hoy), vigente=cubre_fecha(membresia, hoy),
    )


def obtener_membresia(db: Session, membresia_id: int) -> Membresia:
    membresia = db.get(Membresia, membresia_id)
    if membresia is None:
        raise NoEncontradoError("Membresía no encontrada")
    return membresia


def listar_membresias(db: Session, socio_id: int) -> list[Membresia]:
    if db.get(Socio, socio_id) is None:
        raise NoEncontradoError("Socio no encontrado")
    return list(db.scalars(select(Membresia).where(
        Membresia.socio_id == socio_id,
    ).order_by(Membresia.fecha_inicio, Membresia.id)))


def crear_membresia(db: Session, datos: MembresiaCreate) -> Membresia:
    if db.get(Socio, datos.socio_id) is None:
        raise NoEncontradoError("Socio no encontrado")

    membresia = Membresia(**datos.model_dump())
    try:
        db.add(membresia)
        db.commit()
    except SQLAlchemyError:
        db.rollback()
        raise

    db.refresh(membresia)
    return membresia