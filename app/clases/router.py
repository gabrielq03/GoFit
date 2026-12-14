from fastapi import APIRouter, Depends, HTTPException, status, Path, Query
from sqlalchemy.orm import Session

from app.clases import service
from app.clases.schemas import ClaseCreate, ClaseResponse, ClaseDetalleResponse, EstadoClase, MAX_ENTERO_POSTGRES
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