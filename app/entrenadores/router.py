from fastapi import APIRouter, Depends, status, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.entrenadores import service
from app.entrenadores.schemas import EntrenadorCreate, EntrenadorResponse

router = APIRouter(prefix="/entrenadores", tags=["Entrenadores"])

@router.post(
    "",
    response_model=EntrenadorResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar entrenador",
    responses={
        status.HTTP_409_CONFLICT: {
            "description": "El correo ya está registrado.",
        },
    },
)
def registrar_entrenador(datos: EntrenadorCreate, db: Session = Depends(get_db)):
    try:
        return service.crear_entrenador(db, datos)
    except service.EmailDuplicadoError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        ) from error