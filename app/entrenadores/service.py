from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.entrenadores.models import Entrenador
from app.entrenadores.schemas import EntrenadorCreate


def crear_entrenador(db: Session, datos: EntrenadorCreate) -> Entrenador:
    entrenador = Entrenador(**datos.model_dump())

    try:
        db.add(entrenador)
        db.commit()
    except SQLAlchemyError:
        db.rollback()
        raise

    db.refresh(entrenador)
    return entrenador