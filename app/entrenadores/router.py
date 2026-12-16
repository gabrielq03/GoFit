from fastapi import APIRouter, Depends, HTTPException, Path, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.entrenadores import service
from app.entrenadores.schemas import EntrenadorCreate, EntrenadorResponse, EntrenadorUpdate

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

@router.get(
    "",
    response_model=list[EntrenadorResponse],
    status_code=status.HTTP_200_OK,
    summary="Listar entrenadores",
)
def listar_entrenadores(
    activo: bool | None = Query(
        default=None,
        description="Con true devuelve activos. Con false devuelve inactivos. "
        "Si se omite, devuelve ambos estados.",
    ),
    db: Session = Depends(get_db),
):
    return service.listar_entrenadores(db, activo=activo)

@router.get(
    "/{id}",
    response_model=EntrenadorResponse,
    status_code=status.HTTP_200_OK,
    summary="Consultar un entrenador",
    responses={
        status.HTTP_404_NOT_FOUND: {"description": "Entrenador no encontrado."},
    },
)
def consultar_entrenador(
    id: int = Path(gt=0, description="ID del entrenador. Debe ser un entero positivo."),
    db: Session = Depends(get_db),
):
    entrenador = service.obtener_entrenador(db, id)
    if entrenador is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Entrenador no encontrado",
        )

    return entrenador

@router.put(
    "/{id}",
    response_model=EntrenadorResponse,
    status_code=status.HTTP_200_OK,
    summary="Editar un entrenador",
    responses={
        status.HTTP_404_NOT_FOUND: {"description": "Entrenador no encontrado."},
        status.HTTP_409_CONFLICT: {
            "description": "El correo ya pertenece a otro entrenador.",
        },
    },
)
def editar_entrenador(
    datos: EntrenadorUpdate,
    id: int = Path(gt=0, description="ID del entrenador. Debe ser un entero positivo."),
    db: Session = Depends(get_db),
):
    try:
        entrenador = service.actualizar_entrenador(db, id, datos)
    except service.EmailDuplicadoError as error:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(error),
        ) from error

    if entrenador is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Entrenador no encontrado",
        )

    return entrenador

@router.delete(
    "/{id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Dar de baja un entrenador",

    description=(
        "Conserva la ficha y marca al entrenador como inactivo. "
        "Para cada clase activa busca un sustituto disponible, priorizando "
        "menos minutos de clase ese día y, en caso de empate, el menor ID. "
        "Si hay sustituto, conserva las reservas. Si nadie puede cubrirla, "
        "desactiva la clase y elimina solo las reservas futuras. "
        "Repetir la baja no vuelve a procesar las clases."
    ),
    response_description="Baja completada o entrenador ya inactivo. Sin cuerpo.",

    responses={
        status.HTTP_404_NOT_FOUND: {
            "description": "Entrenador no encontrado."
        },
    },
)
def dar_de_baja_entrenador(
    id: int = Path(
        gt=0,
        description="ID del entrenador. Debe ser un entero positivo.",
    ),
    db: Session = Depends(get_db),
):
    entrenador = service.dar_de_baja_entrenador(db, id)

    if entrenador is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Entrenador no encontrado",
        )