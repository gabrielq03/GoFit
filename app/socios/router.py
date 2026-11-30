from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.socios import service
from app.socios.schemas import SocioCreate, SocioResponse

router = APIRouter(prefix="/socios", tags=["Socios"])


@router.post(
    "", response_model=SocioResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar socio",
    description="Registra un socio activo con un correo único.",
)
def registrar_socio(datos: SocioCreate, db: Session = Depends(get_db)):
    try:
        return service.crear_socio(db, datos)
    except service.EmailDuplicadoError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    except SQLAlchemyError as error:
        raise HTTPException(status_code=500, detail="Error al registrar el socio") from error


@router.get("", response_model=list[SocioResponse], summary="Listar socios",
            description="Devuelve el listado básico de socios.")
def listar_socios(db: Session = Depends(get_db)):
    return service.listar_socios(db)


@router.get("/{socio_id}", response_model=SocioResponse, summary="Consultar socio",
            description="Devuelve los datos de un socio por su identificador.")
def consultar_socio(socio_id: int, db: Session = Depends(get_db)):
    socio = service.obtener_socio_por_id(db, socio_id)
    if socio is None:
        raise HTTPException(status_code=404, detail="Socio no encontrado")
    return socio
