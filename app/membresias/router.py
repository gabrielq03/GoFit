from datetime import date, datetime

from fastapi import APIRouter, Depends, HTTPException, Path, Query
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.membresias import service
from app.membresias.schemas import MembresiaCancelar, MembresiaResponse, MembresiaUpdate
from app.socios.schemas import ErrorResponse

router = APIRouter(prefix="/membresias", tags=["Membresías"])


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


@router.put("/{membresia_id}", response_model=MembresiaResponse, summary="Editar membresía",
            description="Corrige ambas fechas sin cambiar el socio. Rechaza solapes inclusivos.",
            responses={404: {"model": ErrorResponse}, 409: {"model": ErrorResponse},
                       500: {"model": ErrorResponse}})
def editar_membresia(datos: MembresiaUpdate, membresia_id: int = Path(gt=0),
                     db: Session = Depends(get_db), ahora: datetime = Depends(service.momento_actual)):
    try:
        membresia = service.editar_membresia(db, membresia_id, datos, ahora)
        return service.respuesta_membresia(membresia, ahora.date())
    except service.NoEncontradoError as error:
        raise HTTPException(404, str(error)) from error
    except service.ConflictoMembresiaError as error:
        raise HTTPException(409, str(error)) from error
    except SQLAlchemyError as error:
        raise HTTPException(500, "Error al editar la membresía") from error


@router.post("/{membresia_id}/cancelar", response_model=MembresiaResponse,
             summary="Cancelar membresía",
             description="Registra el último día de cobertura sin borrar ni cambiar las fechas originales.",
             responses={404: {"model": ErrorResponse}, 409: {"model": ErrorResponse},
                        500: {"model": ErrorResponse}})
def cancelar_membresia(datos: MembresiaCancelar, membresia_id: int = Path(gt=0),
                       db: Session = Depends(get_db), ahora: datetime = Depends(service.momento_actual)):
    try:
        membresia = service.cancelar_membresia(db, membresia_id, datos.fecha_cancelacion, ahora)
        return service.respuesta_membresia(membresia, ahora.date())
    except service.NoEncontradoError as error:
        raise HTTPException(404, str(error)) from error
    except service.ConflictoMembresiaError as error:
        raise HTTPException(409, str(error)) from error
    except service.FechaCancelacionError as error:
        raise HTTPException(422, str(error)) from error
    except SQLAlchemyError as error:
        raise HTTPException(500, "Error al cancelar la membresía") from error
