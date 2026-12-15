from datetime import time, timedelta

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.clases.models import Clase

from app.clases.schemas import (
    ClaseCreate,ClaseDetalleResponse,ClaseResponse,
    EntrenadorResumenResponse,EstadoClase,time_to_timedelta,
)

from app.entrenadores.models import Entrenador


class EntrenadorNoEncontradoError(Exception):
    """El entrenador indicado no existe."""

class ConflictoClaseError(Exception):
    """El entrenador no puede impartir la clase solicitada."""

def clases_solapadas(
    db: Session,
    entrenador_id: int,
    hora: time,
    duracion_minutos: int,
    *,
    dia_semana: int | None = None,
    excluir_clase_id: int | None = None,
) -> list[Clase]:
    consulta = select(Clase).where(
        Clase.entrenador_id == entrenador_id,
        Clase.activa.is_(True),
    )
    if dia_semana is not None:
        consulta = consulta.where(Clase.dia_semana == dia_semana)
    if excluir_clase_id is not None:
        consulta = consulta.where(Clase.id != excluir_clase_id)

    inicio = time_to_timedelta(hora)
    fin = inicio + timedelta(minutes=duracion_minutos)
    solapadas = []

    for otra in db.scalars(consulta):
        otro_inicio = time_to_timedelta(otra.hora)
        otro_fin = otro_inicio + timedelta(minutes=otra.duracion_minutos)
        if otro_inicio < fin and inicio < otro_fin:
            solapadas.append(otra)

    return solapadas

def programar_clase(db: Session, datos: ClaseCreate) -> Clase:
    try:
        # El bloqueo dura hasta el commit o el rollback.
        entrenador = db.get(Entrenador, datos.entrenador_id, with_for_update=True)
        if entrenador is None:
            raise EntrenadorNoEncontradoError("Entrenador no encontrado")
        if not entrenador.activo:
            raise ConflictoClaseError("El entrenador está inactivo")

        if clases_solapadas(
            db,
            datos.entrenador_id,
            datos.hora,
            datos.duracion_minutos,
            dia_semana=datos.dia_semana,
        ):
            raise ConflictoClaseError("El entrenador ya tiene una clase activa en ese horario")

        clase = Clase(**datos.model_dump())
        db.add(clase)
        db.commit()
    except (EntrenadorNoEncontradoError, ConflictoClaseError, SQLAlchemyError):
        db.rollback()
        raise

    db.refresh(clase)
    return clase

def listar_clases(db: Session,*,estado: EstadoClase = "activa",dia_semana: int | None = None,entrenador_id: int | None = None) -> list[Clase]:
    consulta = select(Clase)

    if estado != "todas":
        consulta = consulta.where(Clase.activa.is_(estado == "activa"))
    if dia_semana is not None:
        consulta = consulta.where(Clase.dia_semana == dia_semana)
    if entrenador_id is not None:
        consulta = consulta.where(Clase.entrenador_id == entrenador_id)

    consulta = consulta.order_by(Clase.dia_semana, Clase.hora, Clase.id)
    return list(db.scalars(consulta))


def obtener_clase(db: Session, clase_id: int) -> ClaseDetalleResponse | None:
    consulta = (
        select(Clase, Entrenador)
        .join(Entrenador, Clase.entrenador_id == Entrenador.id)
        .where(Clase.id == clase_id)
    )
    fila = db.execute(consulta).one_or_none()
    if fila is None:
        return None

    clase, entrenador = fila
    datos_clase = ClaseResponse.model_validate(clase)
    return ClaseDetalleResponse(
        **datos_clase.model_dump(),
        entrenador=EntrenadorResumenResponse.model_validate(entrenador),
    )