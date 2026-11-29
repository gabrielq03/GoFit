from fastapi import FastAPI

app = FastAPI(title="GoFit API", version="0.1.0")


@app.get("/health", summary="Estado de la API", description="Comprueba que la API está en marcha.")
def health() -> dict[str, str]:
    return {"status": "ok"}
