from sqlalchemy import select
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.socios.models import Socio
from app.socios.schemas import SocioCreate


class EmailDuplicadoError(Exception):
    pass


def obtener_socio_por_email(db: Session, email: str) -> Socio | None:
    return db.scalar(select(Socio).where(Socio.email == email))


def crear_socio(db: Session, datos: SocioCreate) -> Socio:
    if obtener_socio_por_email(db, datos.email) is not None:
        raise EmailDuplicadoError("Ya existe un socio con ese correo electrónico")

    socio = Socio(**datos.model_dump())
    try:
        db.add(socio)
        db.commit()
    except IntegrityError as error:
        db.rollback()
        original = error.orig
        if (
            getattr(original, "pgcode", None) == "23505"
            and getattr(getattr(original, "diag", None), "constraint_name", None)
            == "socios_email_key"
        ):
            raise EmailDuplicadoError("Ya existe un socio con ese correo electrónico") from error
        raise
    except SQLAlchemyError:
        db.rollback()
        raise

    db.refresh(socio)
    return socio


def listar_socios(db: Session) -> list[Socio]:
    return list(db.scalars(select(Socio).order_by(Socio.id)).all())


def obtener_socio_por_id(db: Session, socio_id: int) -> Socio | None:
    return db.get(Socio, socio_id)

def dar_de_baja_socio(db: Session, socio_id: int) -> Socio | None:
    socio = obtener_socio_por_id(db, socio_id)
    if socio is None:
        return None

    socio.activo = False
    try:
        db.commit()
    except SQLAlchemyError:
        db.rollback()
        raise

    db.refresh(socio)
    return socio
