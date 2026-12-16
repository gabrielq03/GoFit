from datetime import datetime, time, timedelta
from uuid import uuid4

import pytest
from sqlalchemy import select

from app.clases import service
from app.clases.models import Clase
from app.entrenadores.models import Entrenador
from app.inscripciones.models import Inscripcion
from app.socios.models import Socio


@pytest.fixture
def clase_aforo(db):
    hoy = service._ahora_local(db).date()

    entrenador = Entrenador(
        nombre="Ana", apellidos="Prueba", email=f"{uuid4().hex}@example.com"
    )
    db.add(entrenador)
    db.flush()

    clase = Clase(
        nombre="Pilates",
        entrenador_id=entrenador.id,
        dia_semana=hoy.isoweekday(),
        hora=time(10),
        aforo_maximo=12,
    )
    db.add(clase)
    db.commit()
    return clase, hoy


def crear_inscripciones(db, clase_id, fecha, cantidad):
    for _ in range(cantidad):
        socio = Socio(
            nombre="Socio", apellidos="Prueba", email=f"{uuid4().hex}@example.com"
        )
        db.add(socio)
        db.flush()
        db.add(Inscripcion(socio_id=socio.id, clase_id=clase_id, fecha_clase=fecha))
    db.commit()


@pytest.mark.parametrize("nuevo_aforo", [2, 3, 15])
def test_cambia_aforo_y_conserva_inscripciones(client, db, clase_aforo, nuevo_aforo):
    clase, hoy = clase_aforo
    crear_inscripciones(db, clase.id, hoy - timedelta(days=7), 4)
    for dias in (7, 14):
        crear_inscripciones(db, clase.id, hoy + timedelta(days=dias), 2)

    consulta = (
        select(Inscripcion.id, Inscripcion.socio_id, Inscripcion.fecha_clase)
        .where(Inscripcion.clase_id == clase.id)
        .order_by(Inscripcion.id)
    )
    inscripciones_anteriores = db.execute(consulta).all()
    ruta = f"/clases/{clase.id}"
    ficha_anterior = client.get(ruta).json()

    respuesta = client.patch(ruta, json={"aforo_maximo": nuevo_aforo})

    assert respuesta.status_code == 200
    ficha_esperada = ficha_anterior | {"aforo_maximo": nuevo_aforo}
    assert respuesta.json() == {"clase": ficha_esperada, "reservas_canceladas": 0}
    assert client.get(ruta).json() == ficha_esperada
    assert db.execute(consulta).all() == inscripciones_anteriores


def test_rechaza_si_una_fecha_supera_el_aforo(client, db, clase_aforo):
    clase, hoy = clase_aforo
    crear_inscripciones(db, clase.id, hoy + timedelta(days=7), 1)
    fecha_conflicto = hoy + timedelta(days=14)
    crear_inscripciones(db, clase.id, fecha_conflicto, 3)
    ruta = f"/clases/{clase.id}"

    respuesta = client.patch(ruta, json={"aforo_maximo": 2})

    assert respuesta.status_code == 409
    assert fecha_conflicto.strftime("%d/%m/%Y") in respuesta.json()["detail"]
    assert client.get(ruta).json()["aforo_maximo"] == 12


@pytest.mark.parametrize(
    ("hora_actual", "codigo"),
    [(time(9, 59), 409), (time(10), 200), (time(10, 1), 200)],
)
def test_cuenta_la_fecha_de_hoy_solo_antes_del_inicio(
    client, db, clase_aforo, monkeypatch, hora_actual, codigo
):
    clase, hoy = clase_aforo
    monkeypatch.setattr(service, "_ahora_local", lambda _: datetime.combine(hoy, hora_actual))
    crear_inscripciones(db, clase.id, hoy, 2)

    respuesta = client.patch(f"/clases/{clase.id}", json={"aforo_maximo": 1})

    assert respuesta.status_code == codigo


def test_rechaza_clase_inactiva_o_inexistente(client, db, clase_aforo):
    clase, _ = clase_aforo
    clase.activa = False
    db.commit()

    assert client.patch(f"/clases/{clase.id}", json={"aforo_maximo": 1}).status_code == 409
    assert client.patch("/clases/2147483647", json={"aforo_maximo": 1}).status_code == 404


@pytest.mark.parametrize(
    "cuerpo",
    [
        {},
        {"aforo_maximo": 0},
        {"aforo_maximo": -1},
        {"aforo_maximo": None},
        {"aforo_maximo": True},
        {"aforo_maximo": "2"},
        {"aforo_maximo": 2.5},
        {"aforo_maximo": 2_147_483_648},
        {"aforo_maximo": 2, "entrenador_id": 1},
    ],
)
def test_rechaza_cuerpo_invalido(client, clase_aforo, cuerpo):
    clase, _ = clase_aforo
    assert client.patch(f"/clases/{clase.id}", json=cuerpo).status_code == 422


def test_rechaza_id_invalido(client):
    assert client.patch("/clases/0", json={"aforo_maximo": 2}).status_code == 422
