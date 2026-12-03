from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.socios import service
from app.socios.schemas import (
    ErrorResponse,
    SocioCreate,
    SocioResponse,
    SocioUpdate,
    ValidationErrorResponse,
)

router = APIRouter(prefix="/socios", tags=["Socios"])


@router.post(
    "", response_model=SocioResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar socio",
    description="Registra un socio activo con un correo único.",
    responses={
        409: {
            "model": ErrorResponse,
            "description": "Ya existe un socio con ese correo electrónico.",
        },
        422: {
            "model": ValidationErrorResponse,
            "description": "Los datos enviados no cumplen el esquema de creación.",
        },
        500: {
            "model": ErrorResponse,
            "description": "Error al registrar el socio.",
        },
    },
)
def registrar_socio(datos: SocioCreate, db: Session = Depends(get_db)):
    try:
        return service.crear_socio(db, datos)
    except service.EmailDuplicadoError as error:
        raise HTTPException(status_code=409, detail=str(error)) from error
    except SQLAlchemyError as error:
        raise HTTPException(status_code=500, detail="Error al registrar el socio") from error


@router.get("", response_model=list[SocioResponse], summary="Listar socios",
            description="Devuelve el listado básico de socios.",
            responses={
                500: {"description": "Error interno al consultar los socios."},
            })
def listar_socios(db: Session = Depends(get_db)):
    return service.listar_socios(db)


@router.get("/{socio_id}", response_model=SocioResponse, summary="Consultar socio",
            description="Devuelve los datos de un socio por su identificador.",
            responses={
                404: {
                    "model": ErrorResponse,
                    "description": "No existe un socio con ese identificador.",
                },
                422: {
                    "model": ValidationErrorResponse,
                    "description": "El identificador debe ser un entero válido.",
                },
                500: {"description": "Error interno al consultar el socio."},
            })
def consultar_socio(socio_id: int, db: Session = Depends(get_db)):
    socio = service.obtener_socio_por_id(db, socio_id)
    if socio is None:
        raise HTTPException(status_code=404, detail="Socio no encontrado")
    return socio

@router.put(
    "/{socio_id}",
    response_model=SocioResponse,
    status_code=status.HTTP_200_OK,
    summary="Actualizar socio",
    description="Actualiza el nombre, los apellidos, el correo y el teléfono de un socio.",
    responses={
        404: {
            "model": ErrorResponse,
            "description": "No existe un socio con ese identificador.",
        },
        409: {
            "model": ErrorResponse,
            "description": "El correo electrónico pertenece a otro socio.",
        },
        422: {
            "model": ValidationErrorResponse,
            "description": "El identificador o los datos de edición no son válidos.",
        },
        500: {
            "model": ErrorResponse,
            "description": "Error al actualizar el socio.",
        },
    },
)
def actualizar_socio(socio_id: int,datos: SocioUpdate,db: Session = Depends(get_db)) -> SocioResponse:
    try:
        socio = service.actualizar_socio(db, socio_id, datos)
    except service.EmailDuplicadoError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        ) from error
    except SQLAlchemyError as error:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error al actualizar el socio",
        ) from error

    if socio is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Socio no encontrado",
        )

    return socio

@router.delete(
    "/{socio_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Dar de baja socio",
    description="Marca un socio como inactivo sin borrar sus datos.",
    responses={
        404: {"model": ErrorResponse, "description": "No existe un socio con ese identificador."},
        500: {"model": ErrorResponse, "description": "Error al dar de baja el socio."},
    },
)
def dar_de_baja_socio(socio_id: int, db: Session = Depends(get_db)):
    try:
        socio = service.dar_de_baja_socio(db, socio_id)
    except SQLAlchemyError as error:
        raise HTTPException(status_code=500, detail="Error al dar de baja el socio") from error
    if socio is None:
        raise HTTPException(status_code=404, detail="Socio no encontrado")

