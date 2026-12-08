from sqlalchemy.exc import SQLAlchemyError,IntegrityError
from sqlalchemy import select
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

def listar_entrenadores(db: Session, activo: bool | None = None) -> list[Entrenador]:
    consulta = select(Entrenador).order_by(Entrenador.id)
    if activo is not None:
        consulta = consulta.where(Entrenador.activo == activo)

    return list(db.scalars(consulta))

def obtener_entrenador(db: Session, entrenador_id: int) -> Entrenador | None:
    return db.get(Entrenador, entrenador_id)