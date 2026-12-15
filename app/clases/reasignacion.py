from datetime import datetime

from sqlalchemy import DateTime, func, select
from sqlalchemy.orm import Session

from app.clases.models import Clase
from app.clases.service import (
    ConflictoClaseError,
    EntrenadorNoEncontradoError,
    clases_solapadas,
)
from app.entrenadores.models import Entrenador
from app.inscripciones.models import Inscripcion


class ClaseNoEncontradaError(Exception):
    """La clase indicada no existe."""


def _hay_solape_en_reservas(db: Session, clase: Clase, ocupadas: list[Clase]) -> bool:
    ahora = db.scalar(
        select(func.timezone("Europe/Madrid", func.clock_timestamp(), type_=DateTime()))
    )
    ids_ocupados = [otra.id for otra in ocupadas]

    consulta = (
        select(Inscripcion.clase_id, Inscripcion.fecha_clase)
        .where(
            Inscripcion.clase_id.in_([clase.id, *ids_ocupados]),
            Inscripcion.fecha_clase >= ahora.date(),
        )
        .distinct()
    )
    reservas = db.execute(consulta).all()

    fechas_clase = {
        fecha
        for clase_id, fecha in reservas
        if clase_id == clase.id and datetime.combine(fecha, clase.hora) > ahora
    }
    fechas_ocupadas = {fecha for clase_id, fecha in reservas if clase_id != clase.id}
    dias_ocupados = {otra.dia_semana for otra in ocupadas}

    return (
        bool(fechas_clase & fechas_ocupadas)
        or any(fecha.isoweekday() in dias_ocupados for fecha in fechas_clase)
        or any(
            fecha.isoweekday() == clase.dia_semana
            and datetime.combine(fecha, clase.hora) > ahora
            for fecha in fechas_ocupadas
        )
    )


def validar_reasignacion(db: Session, clase_id: int, entrenador_id: int) -> Clase:
    db.flush()
    entrenador = db.get(
        Entrenador, entrenador_id, with_for_update=True, populate_existing=True
    )
    clase = db.get(Clase, clase_id, with_for_update=True, populate_existing=True)

    if clase is None:
        raise ClaseNoEncontradaError("Clase no encontrada")
    if entrenador is None:
        raise EntrenadorNoEncontradoError("Entrenador no encontrado")
    if not clase.activa:
        raise ConflictoClaseError("La clase está inactiva")
    if not entrenador.activo:
        raise ConflictoClaseError("El entrenador está inactivo")

    ocupadas = clases_solapadas(
        db,
        entrenador_id,
        clase.hora,
        clase.duracion_minutos,
        excluir_clase_id=clase.id,
    )
    if any(otra.dia_semana == clase.dia_semana for otra in ocupadas):
        raise ConflictoClaseError("El entrenador ya tiene una clase activa en ese horario")
    if ocupadas and _hay_solape_en_reservas(db, clase, ocupadas):
        raise ConflictoClaseError("El entrenador no está disponible en una fecha con reservas")

    return clase


def reasignar_entrenador(db: Session, clase_id: int, entrenador_id: int) -> Clase:
    """Prepara el cambio para que el llamador confirme o revierta la transacción."""
    clase = validar_reasignacion(db, clase_id, entrenador_id)
    clase.entrenador_id = entrenador_id
    db.flush()
    return clase
