from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Path, Query, status
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.membresias import service
from app.membresias.schemas import MembresiaCreate, MembresiaResponse
from app.socios.schemas import ErrorResponse, ValidationErrorResponse

router = APIRouter(prefix="/membresias", tags=["Membresías"])


@router.post("", response_model=MembresiaResponse, status_code=status.HTTP_201_CREATED,
             summary="Asignar membresía",
             description="Registra la membresía de un socio con fecha de inicio, fecha de fin y precio.",
             responses={
                 404: {"model": ErrorResponse, "description": "No existe un socio con ese identificador."},
                 422: {"model": ValidationErrorResponse, "description": "Los datos enviados no son válidos."},
                 500: {"model": ErrorResponse, "description": "Error al crear la membresía."},
             })
def crear_membresia(datos: MembresiaCreate, db: Session = Depends(get_db),
                    hoy: date = Depends(service.fecha_actual)):
    try:
        return service.respuesta_membresia(service.crear_membresia(db, datos), hoy)
    except service.NoEncontradoError as error:
        raise HTTPException(404, str(error)) from error
    except SQLAlchemyError as error:
        raise HTTPException(500, "Error al crear la membresía") from error


@router.get("", response_model=list[MembresiaResponse], summary="Consultar membresías del socio",
            description="Incluye historial, fechas y vigencia con ambos días incluidos.",
            responses={404: {"model": ErrorResponse}, 500: {"model": ErrorResponse}})
def listar_membresias(socio_id: int = Query(gt=0), db: Session = Depends(get_db),
                     hoy: date = Depends(service.fecha_actual)):
    try:
        return [service.respuesta_membresia(m, hoy) for m in service.listar_membresias(db, socio_id)]
    except service.NoEncontradoError as error:
        raise HTTPException(404, str(error)) from error
    except SQLAlchemyError as error:
        raise HTTPException(500, "Error al consultar las membresías") from error


@router.get("/{membresia_id}", response_model=MembresiaResponse, summary="Consultar membresía",
            description="Devuelve una membresía por ID, incluso si está vencida o cancelada.",
            responses={404: {"model": ErrorResponse}, 500: {"model": ErrorResponse}})
def consultar_membresia(membresia_id: int = Path(gt=0), db: Session = Depends(get_db),
                       hoy: date = Depends(service.fecha_actual)):
    try:
        return service.respuesta_membresia(service.obtener_membresia(db, membresia_id), hoy)
    except service.NoEncontradoError as error:
        raise HTTPException(404, str(error)) from error
    except SQLAlchemyError as error:
        raise HTTPException(500, "Error al consultar la membresía") from error