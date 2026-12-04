"""Operaciones compartidas para US-04 y la futura implementación de US-10/11."""
from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.clases.models import Clase
from app.inscripciones.models import Inscripcion


def cancelar_inscripcion(inscripcion: Inscripcion) -> bool:
    """No confirma la transacción: el servicio que coordina decide el commit."""
    if inscripcion.cancelada:
        return False
    inscripcion.cancelada = True
    return True


def plazas_disponibles(db: Session, clase_id: int, fecha: date) -> int:
    clase = db.get(Clase, clase_id)
    if clase is None:
        raise ValueError("Clase no encontrada")
    db.flush()
    ocupadas = db.scalar(select(func.count()).select_from(Inscripcion).where(
        Inscripcion.clase_id == clase_id,
        Inscripcion.fecha_clase == fecha,
        Inscripcion.cancelada.is_(False),
    ))
    return max(0, clase.aforo_maximo - ocupadas)
