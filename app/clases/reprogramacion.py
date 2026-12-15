from datetime import timedelta

from sqlalchemy import delete, extract, select
from sqlalchemy.orm import Session

from app.clases import service
from app.clases.models import Clase
from app.clases.reasignacion import ClaseNoEncontradaError
from app.clases.schemas import ClaseReprogramacion
from app.clases.service import ConflictoClaseError
from app.entrenadores.models import Entrenador
from app.inscripciones.models import Inscripcion


def _cancelar_reservas_afectadas(db: Session, clase: Clase, datos: ClaseReprogramacion) -> int:

    ahora = service._ahora_local(db)
    primera_fecha = ahora.date()

    if clase.hora <= ahora.time():
        primera_fecha += timedelta(days=1)

    consulta = delete(Inscripcion).where(
        Inscripcion.clase_id == clase.id,
        Inscripcion.fecha_clase >= primera_fecha,
    )

    # Si solo cambia el día, conservamos las fechas compatibles.
    if (
        clase.hora == datos.hora
        and clase.duracion_minutos == datos.duracion_minutos
    ):
        consulta = consulta.where(
            extract("isodow", Inscripcion.fecha_clase) != datos.dia_semana
        )

    resultado = db.execute(consulta)

    return resultado.rowcount


def reprogramar_clase(db: Session, clase_id: int, datos: ClaseReprogramacion) -> int:

    entrenador_id = db.scalar(
        select(Clase.entrenador_id).where(Clase.id == clase_id)
    )

    if entrenador_id is None:
        raise ClaseNoEncontradaError("Clase no encontrada")

    # Mismo orden de bloqueo que en la reasignación.
    entrenador = db.get(
        Entrenador,
        entrenador_id,
        with_for_update=True,
        populate_existing=True,
    )

    clase = db.get(
        Clase,
        clase_id,
        with_for_update=True,
        populate_existing=True,
    )

    if clase is None:
        raise ClaseNoEncontradaError("Clase no encontrada")

    if clase.entrenador_id != entrenador_id:
        raise ConflictoClaseError(
            "El entrenador ha cambiado. Vuelve a intentarlo"
        )

    if not clase.activa:
        raise ConflictoClaseError("La clase está inactiva")

    if entrenador is None or not entrenador.activo:
        raise ConflictoClaseError("El entrenador no está disponible")

    # Si el horario es idéntico, conservamos todas las reservas.
    if (
        clase.dia_semana == datos.dia_semana
        and clase.hora == datos.hora
        and clase.duracion_minutos == datos.duracion_minutos
    ):
        return 0

    # Comprobamos la disponibilidad del entrenador.
    if service.clases_solapadas(
        db,
        entrenador_id,
        datos.hora,
        datos.duracion_minutos,
        dia_semana=datos.dia_semana,
        excluir_clase_id=clase.id,
    ):
        raise ConflictoClaseError(
            "El entrenador ya tiene una clase activa en ese horario"
        )

    # Usamos el horario anterior para determinar las reservas futuras.
    canceladas = _cancelar_reservas_afectadas(db, clase, datos)

    # Actualizamos el horario.
    clase.dia_semana = datos.dia_semana
    clase.hora = datos.hora
    clase.duracion_minutos = datos.duracion_minutos

    db.flush()

    return canceladas
