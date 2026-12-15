from datetime import date, datetime, time, timedelta
from uuid import uuid4

import pytest
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from app.clases import service
from app.clases.models import Clase
from app.entrenadores.models import Entrenador
from app.inscripciones.models import Inscripcion
from app.socios.models import Socio


HOY = date(2026, 12, 14)  # Lunes

HORARIO = {
    "dia_semana": 1,
    "hora": "10:00",
    "duracion_minutos": 60,
}


@pytest.fixture
def clase(db, monkeypatch):

    monkeypatch.setattr(
        service,
        "_ahora_local",
        lambda _: datetime.combine(HOY, time(9)),
    )

    entrenador = Entrenador(
        nombre="Ana",
        apellidos="Prueba",
        email=f"{uuid4().hex}@example.com",
    )

    db.add(entrenador)
    db.flush()

    ficha = Clase(
        nombre="Pilates",
        entrenador_id=entrenador.id,
        dia_semana=1,
        hora=time(10),
        duracion_minutos=60,
        aforo_maximo=12,
    )

    db.add(ficha)
    db.commit()

    return ficha


def reservar(db, clase_id, *dias):

    for dia in dias:
        socio = Socio(
            nombre="Leo",
            apellidos="Prueba",
            email=f"{uuid4().hex}@example.com",
        )

        db.add(socio)
        db.flush()

        db.add(
            Inscripcion(
                socio_id=socio.id,
                clase_id=clase_id,
                fecha_clase=HOY + timedelta(days=dia),
            )
        )

    db.commit()


def reservas(db, clase_id):

    consulta = (
        select(Inscripcion.id, Inscripcion.fecha_clase)
        .where(Inscripcion.clase_id == clase_id)
        .order_by(Inscripcion.id)
    )

    return db.execute(consulta).all()


def test_cambia_dia_y_conserva_fechas_compatibles(client, db, clase):

    ruta = f"/clases/{clase.id}"

    reservar(db, clase.id, -7, 0, 7, 7, 8)

    antes = reservas(db, clase.id)

    martes = HORARIO | {"dia_semana": 2}

    respuesta = client.patch(ruta, json=martes)

    assert respuesta.status_code == 200
    assert respuesta.json()["reservas_canceladas"] == 3
    assert respuesta.json()["clase"]["dia_semana"] == 2

    assert client.get(ruta).json() == respuesta.json()["clase"]

    assert reservas(db, clase.id) == [antes[0], antes[-1]]

    repetida = client.patch(ruta, json=martes)

    assert repetida.status_code == 200
    assert repetida.json()["reservas_canceladas"] == 0

    assert reservas(db, clase.id) == [antes[0], antes[-1]]


@pytest.mark.parametrize(
    ("ahora", "cambio", "canceladas"),
    [
        (time(9), {"hora": "08:00"}, 2),
        (time(10), {"hora": "12:00"}, 1),
        (time(11), {"hora": "12:00"}, 1),
        (time(9), {"duracion_minutos": 45}, 2),
    ],
)
def test_usa_el_inicio_anterior(
    client,
    db,
    clase,
    monkeypatch,
    ahora,
    cambio,
    canceladas,
):

    monkeypatch.setattr(
        service,
        "_ahora_local",
        lambda _: datetime.combine(HOY, ahora),
    )

    reservar(db, clase.id, -7, 0, 7)

    antes = reservas(db, clase.id)

    datos = HORARIO | cambio

    respuesta = client.patch(
        f"/clases/{clase.id}",
        json=datos,
    )

    assert respuesta.status_code == 200
    assert respuesta.json()["reservas_canceladas"] == canceladas

    assert respuesta.json()["clase"]["hora"] == datos["hora"] + ":00"

    assert (
        respuesta.json()["clase"]["duracion_minutos"]
        == datos["duracion_minutos"]
    )

    assert reservas(db, clase.id) == antes[:-canceladas]


def test_rechaza_solape_y_acepta_clases_contiguas(client, db, clase):

    otra = Clase(
        nombre="Yoga",
        entrenador_id=clase.entrenador_id,
        dia_semana=1,
        hora=time(12),
        duracion_minutos=60,
        aforo_maximo=8,
    )

    db.add(otra)
    db.commit()

    reservar(db, clase.id, 7)
    reservar(db, otra.id, 7)

    ruta = f"/clases/{clase.id}"

    respuesta = client.patch(
        ruta,
        json=HORARIO | {"hora": "11:30"},
    )

    assert respuesta.status_code == 409
    assert client.get(ruta).json()["hora"] == "10:00:00"
    assert len(reservas(db, clase.id)) == 1

    respuesta = client.patch(
        ruta,
        json=HORARIO | {"hora": "11:00"},
    )

    assert respuesta.status_code == 200
    assert len(reservas(db, otra.id)) == 1


@pytest.mark.parametrize(
    "campo",
    ["dia_semana", "hora", "duracion_minutos"],
)
def test_horario_incompleto(client, clase, campo):

    datos = HORARIO.copy()
    del datos[campo]

    respuesta = client.patch(
        f"/clases/{clase.id}",
        json=datos,
    )

    assert respuesta.status_code == 422


@pytest.mark.parametrize(
    "cambio",
    [
        {"dia_semana": 8},
        {"hora": "07:59"},
        {"hora": "21:01"},
        {"hora": "10:00Z"},
        {"duracion_minutos": 0},
        {"duracion_minutos": 241},
        {"aforo_maximo": 8},
        {"entrenador_id": 1},
    ],
)
def test_horario_invalido(client, clase, cambio):

    respuesta = client.patch(
        f"/clases/{clase.id}",
        json=HORARIO | cambio,
    )

    assert respuesta.status_code == 422


def test_clase_inactiva_o_id_invalido(client, db, clase):

    clase.activa = False
    db.commit()

    assert client.patch(
        f"/clases/{clase.id}",
        json=HORARIO,
    ).status_code == 409

    assert client.patch(
        "/clases/2147483647",
        json=HORARIO,
    ).status_code == 404

    assert client.patch(
        "/clases/0",
        json=HORARIO,
    ).status_code == 422


def test_revierte_horario_y_reservas_si_falla_el_commit(
    client,
    db,
    clase,
    monkeypatch,
):

    ruta = f"/clases/{clase.id}"

    reservar(db, clase.id, 7)

    antes = reservas(db, clase.id)

    def fallar_commit():

        assert reservas(db, clase.id) == []

        assert db.scalar(
            select(Clase.hora).where(Clase.id == clase.id)
        ) == time(12)

        raise SQLAlchemyError("Fallo simulado")

    monkeypatch.setattr(db, "commit", fallar_commit)

    with pytest.raises(SQLAlchemyError, match="Fallo simulado"):
        client.patch(
            ruta,
            json=HORARIO | {"hora": "12:00"},
        )

    assert client.get(ruta).json()["hora"] == "10:00:00"
    assert reservas(db, clase.id) == antes
