from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.clases.models import Clase
from app.core.database import get_db
from app.entrenadores.models import Entrenador
from app.main import app


def registrar_entrenador(db, *, activo=True):
    entrenador = Entrenador(
        nombre="Lucía",
        apellidos="Prueba",
        email=f"clases-{uuid4().hex}@example.com",
        activo=activo,
    )
    db.add(entrenador)
    db.commit()
    return entrenador.id


def peticion_clase(entrenador_id):
    return {
        "nombre": "Pilates",
        "entrenador_id": entrenador_id,
        "dia_semana": 1,
        "hora": "18:00",
        "aforo_maximo": 12,
    }


@pytest.fixture
def datos_clase(db):
    return peticion_clase(registrar_entrenador(db))


@pytest.mark.parametrize(
    "opcionales",
    [{}, {"descripcion": None}, {"descripcion": "Nivel inicial", "duracion_minutos": 45}],
    ids=["omitidos", "descripcion-nula", "personalizados"],
)
def test_programar_guarda_clase(client, db, datos_clase, opcionales):
    respuesta = client.post("/clases", json=datos_clase | opcionales)
    assert respuesta.status_code == 201
    ficha = respuesta.json()
    assert ficha["id"] > 0
    assert ficha == datos_clase | {
        "id": ficha["id"],
        "hora": "18:00:00",
        "activa": True,
        "descripcion": opcionales.get("descripcion"),
        "duracion_minutos": opcionales.get("duracion_minutos", 60),
    }

    guardada = db.get(Clase, ficha["id"], populate_existing=True)
    assert guardada is not None
    assert guardada.entrenador_id == datos_clase["entrenador_id"]
    assert guardada.hora.isoformat() == ficha["hora"]
    assert guardada.descripcion == ficha["descripcion"]
    assert guardada.duracion_minutos == ficha["duracion_minutos"]
    assert guardada.activa is True

@pytest.mark.parametrize(
    "hora",
    ["08:00", "18:00"],
    ids=["abre-a-las-ocho", "termina-al-cierre"],
)
def test_programar_acepta_cuatro_horas_en_los_limites(client, datos_clase, hora):
    peticion = datos_clase | {"hora": hora, "duracion_minutos": 240}

    respuesta = client.post("/clases", json=peticion)

    assert respuesta.status_code == 201
    assert respuesta.json()["duracion_minutos"] == 240

@pytest.mark.parametrize(
    "cambios",
    [
        pytest.param({"hora": "07:59"}, id="antes-de-apertura"),
        pytest.param({"hora": "21:01"}, id="termina-despues-del-cierre"),
        pytest.param({"hora": "08:00", "duracion_minutos": 241}, id="supera-cuatro-horas"),
  
        pytest.param({"hora": "24:00"}, id="hora-invalida"),
        pytest.param({"hora": "18:00:00Z"}, id="hora-con-zona"),
        pytest.param({"hora": 3600}, id="hora-numerica"),
        pytest.param({"dia_semana": 8}, id="dia-invalido"),
        pytest.param({"duracion_minutos": 0}, id="duracion-invalida"),
        pytest.param({"aforo_maximo": 0}, id="aforo-invalido"),
        pytest.param({"entrenador_id": 0}, id="entrenador-id-invalido"),
        pytest.param({"nombre": " "}, id="nombre-vacio"),
        pytest.param({"id": 1}, id="id-en-cuerpo"),
        pytest.param({"activa": False}, id="estado-en-cuerpo"),
    ],
)
def test_programar_rechaza_datos_invalidos(client, datos_clase, cambios):
    assert client.post("/clases", json=datos_clase | cambios).status_code == 422


def test_programar_rechaza_entrenador_inexistente(client, db, datos_clase):
    id_inexistente = db.scalar(select(func.max(Entrenador.id))) + 1
    respuesta = client.post("/clases", json=datos_clase | {"entrenador_id": id_inexistente})
    assert respuesta.status_code == 404


def test_programar_rechaza_entrenador_inactivo(client, db):
    entrenador_id = registrar_entrenador(db, activo=False)
    respuesta = client.post("/clases", json=peticion_clase(entrenador_id))
    assert respuesta.status_code == 409
    assert respuesta.json() == {"detail": "El entrenador está inactivo"}


@pytest.mark.parametrize(
    ("hora", "esperado"),
    [("17:00", 201), ("17:30", 409), ("18:00", 409), ("18:30", 409), ("19:00", 201)],
)
def test_programar_distingue_solapes_y_clases_contiguas(client, datos_clase, hora, esperado):
    assert client.post("/clases", json=datos_clase).status_code == 201
    respuesta = client.post("/clases", json=datos_clase | {"hora": hora})
    assert respuesta.status_code == esperado


def test_programar_permite_solape_en_otro_dia_o_con_otro_entrenador(client, db, datos_clase):
    otro_id = registrar_entrenador(db)
    assert client.post("/clases", json=datos_clase).status_code == 201
    assert client.post("/clases", json=datos_clase | {"dia_semana": 2}).status_code == 201
    assert client.post("/clases", json=datos_clase | {"entrenador_id": otro_id}).status_code == 201


def test_programar_ignora_clases_inactivas(client, db, datos_clase):
    primera = client.post("/clases", json=datos_clase)
    assert primera.status_code == 201
    clase = db.get(Clase, primera.json()["id"])
    clase.activa = False
    db.commit()

    assert client.post("/clases", json=datos_clase).status_code == 201


def test_dos_altas_concurrentes_dejan_una_sola_clase(postgres_engine, monkeypatch):
    with Session(postgres_engine) as db:
        entrenador_id = registrar_entrenador(db)
    peticion = peticion_clase(entrenador_id)
    barrera = Barrier(2, timeout=10)

    def override_get_db():
        with Session(postgres_engine) as db:
            barrera.wait()
            yield db

    monkeypatch.setitem(app.dependency_overrides, get_db, override_get_db)
    try:
        with TestClient(app) as cliente, ThreadPoolExecutor(max_workers=2) as pool:
            primera = pool.submit(cliente.post, "/clases", json=peticion)
            segunda = pool.submit(cliente.post, "/clases", json=peticion | {"hora": "18:30"})
            assert sorted([primera.result().status_code, segunda.result().status_code]) == [201, 409]

        with Session(postgres_engine) as db:
            total = db.scalar(
                select(func.count()).select_from(Clase).where(Clase.entrenador_id == entrenador_id)
            )
        assert total == 1
    finally:
        # Estas dos peticiones confirman en conexiones independientes.
        with postgres_engine.begin() as connection:
            connection.execute(delete(Clase).where(Clase.entrenador_id == entrenador_id))
            connection.execute(delete(Entrenador).where(Entrenador.id == entrenador_id))