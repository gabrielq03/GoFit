from datetime import date, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.clases.models import Clase
from app.inscripciones.models import Inscripcion
from app.inscripciones import service as inscripciones_service
from app.membresias.models import Membresia
from app.membresias.schemas import MembresiaResponse, MembresiaUpdate
from app.socios.models import Socio


class NoEncontradoError(Exception):
    pass


class ConflictoMembresiaError(Exception):
    pass


class FechaCancelacionError(Exception):
    pass


def fecha_actual() -> date:
    """Punto único del reloj; FastAPI permite sustituirlo en las pruebas."""
    return momento_actual().date()


def momento_actual() -> datetime:
    """Hora local del gimnasio, igual que las fechas y horas del modelo de clases."""
    return datetime.now()


def fin_efectivo(membresia: Membresia) -> date | None:
    if membresia.fecha_cancelacion is not None:
        return min(membresia.fecha_fin, membresia.fecha_cancelacion)
    # Las cancelaciones antiguas no tienen fecha conocida: no inventamos cobertura.
    return None if membresia.cancelada else membresia.fecha_fin


def cubre_fecha(membresia: Membresia, fecha: date) -> bool:
    fin = fin_efectivo(membresia)
    return fin is not None and membresia.fecha_inicio <= fecha <= fin


def estado_membresia(membresia: Membresia, hoy: date) -> str:
    if membresia.cancelada and (
        membresia.fecha_cancelacion is None or hoy > membresia.fecha_cancelacion
    ):
        return "cancelada"
    if hoy < membresia.fecha_inicio:
        return "futura"
    return "vigente" if cubre_fecha(membresia, hoy) else "vencida"


def respuesta_membresia(membresia: Membresia, hoy: date) -> MembresiaResponse:
    return MembresiaResponse(
        id=membresia.id, socio_id=membresia.socio_id,
        fecha_inicio=membresia.fecha_inicio, fecha_fin=membresia.fecha_fin,
        precio=membresia.precio, cancelada=membresia.cancelada,
        fecha_cancelacion=membresia.fecha_cancelacion,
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


def bloquear_membresia(db: Session, membresia_id: int) -> Membresia:
    membresia = obtener_membresia(db, membresia_id)
    # Serializa cambios del mismo socio, incluso sobre membresías diferentes.
    db.execute(select(Socio.id).where(Socio.id == membresia.socio_id).with_for_update())
    db.refresh(membresia)
    return membresia


def validar_solapamiento(db: Session, socio_id: int, inicio: date, fin: date,
                        excluir_id: int | None = None) -> None:
    otras = db.scalars(select(Membresia).where(Membresia.socio_id == socio_id))
    for otra in otras:
        fin_otra = fin_efectivo(otra)
        if (otra.id != excluir_id and fin_otra is not None
                and inicio <= fin_otra and fin >= otra.fecha_inicio):
            raise ConflictoMembresiaError("El periodo se solapa con otra membresía del socio")


def cancelar_reservas_sin_cobertura(db: Session, socio_id: int, inicio_anterior: date,
                                  fin_anterior: date | None, ahora: datetime) -> None:
    if fin_anterior is None:
        return
    membresias = list(db.scalars(select(Membresia).where(Membresia.socio_id == socio_id)))
    reservas = db.execute(select(Inscripcion, Clase.hora).join(
        Clase, Clase.id == Inscripcion.clase_id,
    ).where(
        Inscripcion.socio_id == socio_id,
        Inscripcion.cancelada.is_(False),
        Inscripcion.fecha_clase >= ahora.date(),
    ).order_by(Inscripcion.id))
    for reserva, hora in reservas:
        if datetime.combine(reserva.fecha_clase, hora) <= ahora:
            continue
        tenia_cobertura = inicio_anterior <= reserva.fecha_clase <= fin_anterior
        tiene_cobertura = any(cubre_fecha(m, reserva.fecha_clase) for m in membresias)
        if tenia_cobertura and not tiene_cobertura:
            inscripciones_service.cancelar_inscripcion(reserva)


def editar_membresia(db: Session, membresia_id: int, datos: MembresiaUpdate,
                     ahora: datetime) -> Membresia:
    try:
        membresia = bloquear_membresia(db, membresia_id)
        inicio_anterior, fin_anterior = membresia.fecha_inicio, fin_efectivo(membresia)
        if membresia.cancelada:
            raise ConflictoMembresiaError("No se puede editar una membresía cancelada")
        validar_solapamiento(db, membresia.socio_id, datos.fecha_inicio, datos.fecha_fin,
                             excluir_id=membresia.id)
        membresia.fecha_inicio = datos.fecha_inicio
        membresia.fecha_fin = datos.fecha_fin
        if "precio" in datos.model_fields_set:
            membresia.precio = datos.precio
        db.flush()
        cancelar_reservas_sin_cobertura(db, membresia.socio_id, inicio_anterior, fin_anterior, ahora)
        db.flush()
        # Mantiene los valores para construir la respuesta sin otra consulta tras el commit.
        db.refresh(membresia)
        db.expunge(membresia)
        db.commit()
        return membresia
    except Exception:
        db.rollback()
        raise


def cancelar_membresia(db: Session, membresia_id: int, fecha_cancelacion: date,
                       ahora: datetime) -> Membresia:
    try:
        membresia = bloquear_membresia(db, membresia_id)
        inicio_anterior, fin_anterior = membresia.fecha_inicio, fin_efectivo(membresia)
        if membresia.cancelada:
            if membresia.fecha_cancelacion != fecha_cancelacion:
                raise ConflictoMembresiaError("La membresía ya tiene otra cancelación registrada")
        else:
            if not membresia.fecha_inicio <= fecha_cancelacion <= membresia.fecha_fin:
                raise FechaCancelacionError("La cancelación debe estar dentro del periodo contratado")
            membresia.cancelada = True
            membresia.fecha_cancelacion = fecha_cancelacion
        db.flush()
        cancelar_reservas_sin_cobertura(db, membresia.socio_id, inicio_anterior, fin_anterior, ahora)
        db.flush()
        db.refresh(membresia)
        db.expunge(membresia)
        db.commit()
        return membresia
    except Exception:
        db.rollback()
        raise
