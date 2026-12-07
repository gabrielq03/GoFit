from sqlalchemy.exc import SQLAlchemyError,IntegrityError
from sqlalchemy.orm import Session

from app.entrenadores.models import Entrenador
from app.entrenadores.schemas import EntrenadorCreate

class EmailDuplicadoError(Exception):
    """El correo ya pertenece a un entrenador."""


def crear_entrenador(db: Session, datos: EntrenadorCreate) -> Entrenador:
    entrenador = Entrenador(**datos.model_dump())

    try:
        db.add(entrenador)
        db.commit()
    except SQLAlchemyError as error:
        db.rollback()
        if isinstance(error, IntegrityError):
            original = error.orig
            codigo = getattr(original, "pgcode", None)
            restriccion = getattr(getattr(original, "diag", None), "constraint_name", None)
            if codigo == "23505" and restriccion == "entrenadores_email_key":
                raise EmailDuplicadoError(
                    "Ya existe un entrenador con ese correo electrónico"
                ) from error
        raise

    db.refresh(entrenador)
    return entrenador