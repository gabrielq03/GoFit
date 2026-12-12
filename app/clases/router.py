from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.clases import service
from app.clases.schemas import ClaseCreate, ClaseResponse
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