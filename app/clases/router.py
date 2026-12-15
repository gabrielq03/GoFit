from fastapi import APIRouter, Depends, HTTPException, status, Path, Query
from sqlalchemy.orm import Session
from sqlalchemy.exc import SQLAlchemyError

from app.clases import service, reasignacion
from app.clases.schemas import (
    MAX_ENTERO_POSTGRES,
    ClaseCambioResponse,
    ClaseCreate,
    ClaseDetalleResponse,
    ClaseReasignacion,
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
    summary="Reasignar el entrenador de una clase",
    description="Actualiza el entrenador de la serie semanal y conserva sus inscripciones.",
    responses={
        status.HTTP_404_NOT_FOUND: {"description": "La clase o el entrenador no existen."},
        status.HTTP_409_CONFLICT: {
            "description": "La clase o el entrenador están inactivos, o hay un solapamiento.",
        },
    },
)
def cambiar_entrenador(
    datos: ClaseReasignacion,
    id: int = Path(gt=0, le=MAX_ENTERO_POSTGRES, description="ID de la clase."),
    db: Session = Depends(get_db),
):
    try:
        reasignacion.reasignar_entrenador(db, id, datos.entrenador_id)
        clase = service.obtener_clase(db, id)
        if clase is None:
            raise reasignacion.ClaseNoEncontradaError("Clase no encontrada")
        respuesta = ClaseCambioResponse(clase=clase, reservas_canceladas=0)
        db.commit()
        return respuesta
    except (reasignacion.ClaseNoEncontradaError, service.EntrenadorNoEncontradoError) as error:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail=str(error)
        ) from error
    except service.ConflictoClaseError as error:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail=str(error)
        ) from error
    except SQLAlchemyError:
        db.rollback()
        raise