from sqlalchemy.exc import SQLAlchemyError,IntegrityError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.entrenadores.models import Entrenador
from app.entrenadores.schemas import EntrenadorCreate, EntrenadorUpdate

from app.clases.models import Clase
from app.clases.reasignacion import reasignar_entrenador
from app.clases.service import ConflictoClaseError, cancelar_clase

class EmailDuplicadoError(Exception):
    """El correo ya pertenece a un entrenador."""


def crear_entrenador(db: Session, datos: EntrenadorCreate) -> Entrenador:

    id_existente = db.scalar(select(Entrenador.id).where(Entrenador.email == datos.email))
    # evita saltos de id, al insertar un usuario con correo duplicado
    if id_existente is not None:
        raise EmailDuplicadoError("Ya existe un entrenador con ese correo electrónico")

    return _guardar_entrenador(db, Entrenador(**datos.model_dump()))


def _guardar_entrenador(db: Session, entrenador: Entrenador) -> Entrenador:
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

def actualizar_entrenador(db: Session, entrenador_id: int, datos: EntrenadorUpdate) -> Entrenador | None:
    entrenador = db.get(Entrenador, entrenador_id, with_for_update=True)
    if entrenador is None:
        return None

    entrenador.nombre = datos.nombre
    entrenador.apellidos = datos.apellidos
    entrenador.email = datos.email
    entrenador.especialidad = datos.especialidad

    return _guardar_entrenador(db, entrenador)

def _cubrir_clases(db: Session, entrenador_id: int) -> None:
    ids_clases = list(
        db.scalars(
            select(Clase.id)
            .where(Clase.entrenador_id == entrenador_id, Clase.activa.is_(True))
            .order_by(Clase.id)
        )
    )
    ids_candidatos = list(
        db.scalars(
            select(Entrenador.id).where(Entrenador.activo.is_(True)).order_by(Entrenador.id)
        )
    )

    for clase_id in ids_clases:
        for candidato_id in ids_candidatos:
            try:
                reasignar_entrenador(db, clase_id, candidato_id)
            except ConflictoClaseError:
                continue
            break
        else:
            cancelar_clase(db, clase_id)


def dar_de_baja_entrenador(db: Session, entrenador_id: int) -> Entrenador | None:
    entrenador = db.get(Entrenador, entrenador_id, with_for_update=True)
    if entrenador is None:
        return None

    if not entrenador.activo:
        return entrenador

    entrenador.activo = False
    try:
        db.flush()
        _cubrir_clases(db, entrenador_id)
        db.commit()
    except SQLAlchemyError:
        db.rollback()
        raise

    db.refresh(entrenador)
    return entrenador