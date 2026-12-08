from fastapi import FastAPI

from app.clases.router import router as clases_router
from app.inscripciones.router import router as inscripciones_router
from app.membresias.router import router as membresias_router
from app.socios.router import router as socios_router
from app.entrenadores.router import router as entrenadores_router

app = FastAPI(title="GoFit API", version="0.1.0")

app.include_router(socios_router)
app.include_router(clases_router)
app.include_router(membresias_router)
app.include_router(inscripciones_router)
app.include_router(entrenadores_router)

@app.get("/health", summary="Estado de la API", description="Comprueba que la API está en marcha.")
def health() -> dict[str, str]:
    return {"status": "ok"}