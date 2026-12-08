from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.entrenadores.models import Entrenador
from app.main import app


@pytest.fixture
def datos_entrenador():
    return {
        "nombre": "  Lucía ",
        "apellidos": "Ramos",
        "email": f"entrenador-{uuid4().hex}@example.com",
    }


@pytest.mark.parametrize("opcionales", [{}, {"especialidad": "Pilates"}])
def test_alta_guarda_ficha_activa(client, db, datos_entrenador, opcionales):
    respuesta = client.post("/entrenadores", json=datos_entrenador | opcionales)
    assert respuesta.status_code == 201

    ficha = respuesta.json()
    assert ficha["id"] > 0
    assert ficha == {
        "id": ficha["id"],
        "nombre": "Lucía",
        "apellidos": "Ramos",
        "email": datos_entrenador["email"],
        "especialidad": opcionales.get("especialidad"),
        "activo": True,
    }

    guardado = db.get(Entrenador, ficha["id"], populate_existing=True)
    assert guardado is not None
    assert guardado.email == datos_entrenador["email"]
    assert guardado.especialidad == opcionales.get("especialidad")
    assert guardado.activo is True


@pytest.mark.parametrize("activo", [True, False], ids=["activo", "inactivo"])
def test_correo_duplicado_conserva_ficha_original(client, db, datos_entrenador, activo):
    alta = client.post("/entrenadores", json=datos_entrenador)
    assert alta.status_code == 201
    entrenador_id = alta.json()["id"]

    original = db.get(Entrenador, entrenador_id)
    assert original is not None
    original.activo = activo
    db.commit()

    duplicado = client.post(
        "/entrenadores", json=datos_entrenador | {"nombre": "Otra ficha"}
    )
    assert duplicado.status_code == 409
    assert duplicado.json() == {
        "detail": "Ya existe un entrenador con ese correo electrónico"
    }

    fichas = db.scalars(
        select(Entrenador).where(Entrenador.email == datos_entrenador["email"])
    ).all()
    assert [(ficha.id, ficha.nombre, ficha.activo) for ficha in fichas] == [
        (entrenador_id, "Lucía", activo)
    ]


@pytest.mark.parametrize("campo", ["nombre", "apellidos", "email"])
def test_rechaza_campo_obligatorio_ausente(client, datos_entrenador, campo):
    datos_entrenador.pop(campo)
    assert client.post("/entrenadores", json=datos_entrenador).status_code == 422


@pytest.mark.parametrize(
    ("campo", "valor"),
    [
        pytest.param("nombre", "   ", id="nombre-vacio"),
        pytest.param("apellidos", "   ", id="apellidos-vacios"),
        pytest.param("email", "sin-arroba", id="correo-invalido"),
        pytest.param("nombre", "a" * 101, id="nombre-largo"),
        pytest.param("apellidos", "a" * 101, id="apellidos-largos"),
        pytest.param("email", f"{'a' * 64}@{'b' * 63}.{'c' * 24}.com", id="correo-largo"),
        pytest.param("especialidad", "a" * 101, id="especialidad-larga"),
        pytest.param("id", 1, id="id-en-el-cuerpo"),
        pytest.param("activo", False, id="estado-en-el-cuerpo"),
    ],
)
def test_rechaza_datos_invalidos(client, datos_entrenador, campo, valor):
    respuesta = client.post("/entrenadores", json=datos_entrenador | {campo: valor})
    assert respuesta.status_code == 422


def test_altas_concurrentes_guardan_una_sola_ficha(
    postgres_engine, datos_entrenador, monkeypatch
):
    barrera = Barrier(2, timeout=10)
    correo = datos_entrenador["email"]

    def get_db_concurrente():
        # Las dos solicitudes llegan con sesiones independientes.
        with Session(postgres_engine) as session:
            barrera.wait()
            yield session

    monkeypatch.setitem(app.dependency_overrides, get_db, get_db_concurrente)
    try:
        with TestClient(app) as cliente, ThreadPoolExecutor(max_workers=2) as pool:
            solicitudes = [
                pool.submit(cliente.post, "/entrenadores", json=datos_entrenador)
                for _ in range(2)
            ]
            codigos = [solicitud.result().status_code for solicitud in solicitudes]

        assert sorted(codigos) == [201, 409]
        with postgres_engine.connect() as connection:
            consulta = select(func.count()).select_from(Entrenador)
            total = connection.scalar(consulta.where(Entrenador.email == correo))
        assert total == 1
    finally:
        # Las solicitudes confirman en sesiones distintas. Limpiamos la ficha creada.
        with postgres_engine.begin() as connection:
            connection.execute(delete(Entrenador).where(Entrenador.email == correo))
