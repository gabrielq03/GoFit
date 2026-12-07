import os
from datetime import date, time, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session
from app.clases.models import Clase
from app.entrenadores.models import Entrenador
from app.core.database import get_db
from app.inscripciones.models import Inscripcion
from app.main import app


VALIDO = {"nombre": "Ana", "apellidos": "García", "email": "ana@example.com"}


@pytest.fixture
def client():
    url = os.getenv("TEST_DATABASE_URL")
    if not url:
        if os.getenv("CI", "").lower() == "true":
            pytest.fail("TEST_DATABASE_URL es obligatorio en CI")
        pytest.skip("Configura TEST_DATABASE_URL con una base PostgreSQL local de pruebas")
    parsed = make_url(url)
    if (parsed.get_backend_name() != "postgresql" or
        parsed.host not in {"localhost", "127.0.0.1", "::1"} or
        parsed.database != "gofit_test"):
        pytest.fail("Solo se permite PostgreSQL local y la base gofit_test")
    engine = create_engine(url)
    try:
        with engine.connect() as connection:
            transaccion = connection.begin()
            db = Session(bind=connection, join_transaction_mode="create_savepoint")
            def override_get_db():
                yield db
            app.dependency_overrides[get_db] = override_get_db
            try:
                with TestClient(app) as test_client:
                    yield test_client
            finally:
                app.dependency_overrides.pop(get_db, None)
                db.close()
                transaccion.rollback()
    finally:
        engine.dispose()


@pytest.fixture
def database_today(client):
    engine = create_engine(os.environ["TEST_DATABASE_URL"])

    def current_date():
        with engine.connect() as connection:
            return connection.scalar(text("SELECT CURRENT_DATE"))

    try:
        yield current_date
    finally:
        engine.dispose()


def test_alta_y_consulta(client, database_today):
    respuesta = client.post("/socios", json=VALIDO | {"telefono": "600123456"})
    assert respuesta.status_code == 201
    socio = respuesta.json()
    assert socio["activo"] is True
    assert socio["fecha_alta"] == database_today().isoformat()
    assert socio["telefono"] == "600123456"
    assert client.get(f"/socios/{socio['id']}").json() == socio
    assert socio in client.get("/socios").json()

def test_editar_socio_y_consultar(client):
    datos_alta = VALIDO | {"telefono": "600123456"}
    alta = client.post("/socios", json=datos_alta)
    assert alta.status_code == 201

    socio_id = alta.json()["id"]
    ruta_socio = f"/socios/{socio_id}"

    nuevo_correo = "ana.editada@example.com"
    datos_edicion = datos_alta | {"email": nuevo_correo}
    edicion = client.put(ruta_socio, json=datos_edicion)
    assert edicion.status_code == 200

    consulta = client.get(ruta_socio)
    assert consulta.status_code == 200
    ficha = consulta.json()
    assert ficha["id"] == socio_id
    assert ficha["email"] == nuevo_correo

def test_sin_telefono(client):
    respuesta = client.post("/socios", json=VALIDO)
    assert respuesta.status_code == 201
    assert respuesta.json()["telefono"] is None


def test_duplicado(client):
    assert client.post("/socios", json=VALIDO).status_code == 201
    respuesta = client.post("/socios", json=VALIDO)
    assert respuesta.status_code == 409
    assert respuesta.json() == {
        "detail": "Ya existe un socio con ese correo electrónico"
    }
    assert len(client.get("/socios").json()) == 1
    assert client.post("/socios", json=VALIDO | {"email": "otro@example.com"}).status_code == 201


@pytest.mark.parametrize("datos", [
    {"apellidos": "García", "email": "ana@example.com"},
    {"nombre": "Ana", "email": "ana@example.com"},
    {"nombre": "Ana", "apellidos": "García"},
    VALIDO | {"email": "no-valido"},
    VALIDO | {"nombre": "   "},
    VALIDO | {"activo": False},
])
def test_datos_invalidos(client, datos):
    assert client.post("/socios", json=datos).status_code == 422
    assert client.get("/socios").json() == []


def test_listado_vacio(client):
    respuesta = client.get("/socios")
    assert respuesta.status_code == 200
    assert respuesta.json() == []


def test_socio_no_encontrado(client):
    respuesta = client.get("/socios/999999")
    assert respuesta.status_code == 404
    assert respuesta.json() == {"detail": "Socio no encontrado"}


def test_restriccion_real(client, monkeypatch):
    # Simula que la consulta previa no vio el registro existente.
    from app.socios import service
    assert client.post("/socios", json=VALIDO).status_code == 201
    monkeypatch.setattr(service, "obtener_socio_por_email", lambda db, email: None)
    assert client.post("/socios", json=VALIDO).status_code == 409
    assert len(client.get("/socios").json()) == 1
    assert client.post("/socios", json=VALIDO | {"email": "nuevo@example.com"}).status_code == 201


def test_baja_socio(client):
    socio_id = client.post("/socios", json=VALIDO).json()["id"]
    respuesta = client.delete(f"/socios/{socio_id}")
    assert respuesta.status_code == 204
    assert client.get(f"/socios/{socio_id}").json()["activo"] is False


def test_baja_socio_no_encontrado(client):
    respuesta = client.delete("/socios/999999")
    assert respuesta.status_code == 404
    assert respuesta.json() == {"detail": "Socio no encontrado"}


def test_baja_cancela_solo_reservas_futuras(client):
    socio_id = client.post("/socios", json=VALIDO).json()["id"]
    db = next(app.dependency_overrides[get_db]())
    entrenador = Entrenador(nombre="Luis", apellidos="Pérez", email="luis@example.com")
    db.add(entrenador)
    db.flush()
    clase = Clase(entrenador_id=entrenador.id, nombre="Yoga", dia_semana=1, hora=time(10, 0), aforo_maximo=10)
    db.add(clase)
    db.flush()
    hoy = date.today()
    for dias in (-1, 0, 1):
        db.add(Inscripcion(socio_id=socio_id, clase_id=clase.id, fecha_clase=hoy + timedelta(days=dias)))
    db.commit()

    assert client.delete(f"/socios/{socio_id}").status_code == 204

    consulta = select(Inscripcion.fecha_clase).where(Inscripcion.socio_id == socio_id)
    fechas = db.scalars(consulta.order_by(Inscripcion.fecha_clase)).all()
    assert fechas == [hoy - timedelta(days=1), hoy]

