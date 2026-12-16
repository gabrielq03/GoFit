from fastapi import APIRouter, Depends, HTTPException, status, Path, Query, Response
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError

from app.clases import service, reasignacion, reprogramacion
from app.clases.schemas import (
    MAX_ENTERO_POSTGRES,
    ClaseCambioAforo,
    ClaseCambioResponse,
    ClaseCreate,
    ClaseDetalleResponse,
    ClaseReasignacion,
    ClaseReprogramacion,
    ClaseResponse,
    EstadoClase,
)

from app.core.database import get_db

router = APIRouter(prefix="/clases", tags=["Clases"])

@router.post(
    "",
    response_model=ClaseResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Programar una clase",
    responses={
        status.HTTP_404_NOT_FOUND: {"description": "El entrenador no existe."},
        status.HTTP_409_CONFLICT: {
            "description": "El entrenador está inactivo o tiene una clase activa solapada.",
        },
    },
)
def programar_clase(datos: ClaseCreate, db: Session = Depends(get_db)):
    try:
        return service.programar_clase(db, datos)
    except service.EntrenadorNoEncontradoError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        ) from error
    except service.ConflictoClaseError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        ) from error

@router.get(
    "",
    response_model=list[ClaseResponse],
    summary="Consultar el horario de clases",
    description=(
        "Combina los filtros de estado, día y entrenador. "
        "Ordena por día, hora e ID. Si no hay coincidencias, devuelve []."
    ),
)
def consultar_horario(
    estado: EstadoClase = Query(
        default="activa",
        description="Activas por defecto. Usa inactiva o todas para consultar otros estados.",
    ),
    dia_semana: int | None = Query(
        default=None, ge=1, le=7, description="1 es lunes y 7 es domingo."
    ),
    entrenador_id: int | None = Query(default=None, gt=0, le=MAX_ENTERO_POSTGRES),
    db: Session = Depends(get_db),
):
    return service.listar_clases(
        db, estado=estado, dia_semana=dia_semana, entrenador_id=entrenador_id
    )


@router.get(
    "/{id}",
    response_model=ClaseDetalleResponse,
    summary="Consultar la ficha de una clase",
    description="Devuelve una clase activa o inactiva con los datos básicos de su entrenador.",
    responses={
        status.HTTP_404_NOT_FOUND: {"description": "La clase no existe."},
    },
)
def consultar_clase(
    id: int = Path(gt=0, le=MAX_ENTERO_POSTGRES, description="ID de la clase."),
    db: Session = Depends(get_db),
):
    clase = service.obtener_clase(db, id)
    if clase is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Clase no encontrada",
        )
    return clase

@router.patch(
    "/{id}",
    response_model=ClaseCambioResponse,
    summary="Editar el entrenador, el aforo o el horario de una clase",
    description=(
        "Envía una sola operación por petición. Usa entrenador_id, aforo_maximo "
        "o los tres campos de horario juntos (dia_semana, hora y duracion_minutos). "
        "Al reprogramar, se cancelan las reservas futuras afectadas según la hora "
        "de inicio anterior. La respuesta indica cuántas se han cancelado."
    ),
    responses={
        status.HTTP_404_NOT_FOUND: {
            "description": "La clase o el entrenador no existen."
        },
        status.HTTP_409_CONFLICT: {
            "description": (
                "Clase inactiva, entrenador no disponible, solapamiento "
                "o más reservas que plazas."
            ),
        },
    },
)
def editar_clase(
    datos: ClaseReasignacion | ClaseCambioAforo | ClaseReprogramacion,
    id: int = Path(
        gt=0,
        le=MAX_ENTERO_POSTGRES,
        description="ID de la clase."
    ),
    db: Session = Depends(get_db),
):
    try:
        canceladas = 0

        if isinstance(datos, ClaseCambioAforo):
            clase = service.cambiar_aforo(db, id, datos.aforo_maximo)

        else:
            if isinstance(datos, ClaseReasignacion):
                reasignacion.reasignar_entrenador(
                    db, id, datos.entrenador_id
                )
            else:
                canceladas = reprogramacion.reprogramar_clase(
                    db, id, datos
                )

            clase = service.obtener_clase(db, id)

        if clase is None:
            raise reasignacion.ClaseNoEncontradaError(
                "Clase no encontrada"
            )

        respuesta = ClaseCambioResponse(
            clase=clase,
            reservas_canceladas=canceladas,
        )

        db.commit()

        return respuesta

    except (
        reasignacion.ClaseNoEncontradaError,
        service.EntrenadorNoEncontradoError,
    ) as error:

        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        ) from error

    except service.ConflictoClaseError as error:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        ) from error

    except SQLAlchemyError:
        db.rollback()
        raise

@router.delete(
    "/{id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    summary="Cancelar una clase",
    description=(
        "Desactiva la clase y elimina sus inscripciones futuras. "
        "Conserva las de fechas pasadas y las de hoy si la clase ya empezó "
        "según la hora de Madrid. Repetir la cancelación devuelve 204."
    ),
    responses={
        204: {"description": "Clase cancelada o ya inactiva. Respuesta sin cuerpo."},
        404: {"description": "La clase no existe."},
    },
)
def cancelar_clase(
    id: int = Path(
        gt=0,
        le=MAX_ENTERO_POSTGRES,
        description="ID de la clase.",
    ),
    db: Session = Depends(get_db),
) -> Response:

    try:
        clase = service.cancelar_clase(db, id)

        if clase is None:
            db.rollback()

            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Clase no encontrada",
            )

        db.commit()

    except SQLAlchemyError:
        db.rollback()
        raise

    return Response(status_code=status.HTTP_204_NO_CONTENT)