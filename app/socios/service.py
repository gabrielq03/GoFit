from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from app.socios.models import Socio
from app.socios.schemas import SocioCreate


def crear_socio(db: Session, datos: SocioCreate) -> Socio:
    socio = Socio(**datos.model_dump())
    try:
        db.add(socio)
        db.commit()
    except SQLAlchemyError:
        db.rollback()
        raise
    db.refresh(socio)
    return socio
