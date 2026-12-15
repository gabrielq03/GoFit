from datetime import date, time, timedelta
from uuid import uuid4

import pytest
from sqlalchemy import select

from app.clases.models import Clase
from app.clases.reasignacion import reasignar_entrenador
from app.entrenadores.models import Entrenador
from app.inscripciones.models import Inscripcion
from app.socios.models import Socio


@pytest.fixture
def datos_reasignacion(db):
    original, sustituto = [
        Entrenador(nombre=nombre, apellidos="Prueba", email=f"{uuid4().hex}@example.com")
        for nombre in ("Ana", "Bruno")
    ]
    socio = Socio(nombre="Clara", apellidos="Prueba", email=f"{uuid4().hex}@example.com")
    db.add_all([original, sustituto, socio])
    db.flush()

    clase = Clase(
        nombre="Pilates",
        entrenador_id=original.id,
        dia_semana=1,
        hora=time(10),
        duracion_minutos=60,
        aforo_maximo=12,
    )
    db.add(clase)
    db.flush()

    hoy = date.today()
    martes_futuro = hoy + timedelta(days=(1 - hoy.weekday()) % 7 + 7)
    reservas = [
        Inscripcion(socio_id=socio.id, clase_id=clase.id, fecha_clase=fecha)
        for fecha in (hoy - timedelta(days=7), martes_futuro)
    ]
    db.add_all(reservas)
    db.commit()
    return clase, original, sustituto, reservas


def test_reasigna_y_conserva_las_reservas(client, db, datos_reasignacion):
    clase, _, sustituto, _ = datos_reasignacion
    consulta = (
        select(Inscripcion.id, Inscripcion.socio_id, Inscripcion.clase_id, Inscripcion.fecha_clase)
        .where(Inscripcion.clase_id == clase.id)
        .order_by(Inscripcion.id)
    )
    antes = db.execute(consulta).all()

    respuesta = client.patch(f"/clases/{clase.id}", json={"entrenador_id": sustituto.id})

    assert respuesta.status_code == 200
    assert respuesta.json()["clase"]["entrenador_id"] == sustituto.id
    assert respuesta.json()["reservas_canceladas"] == 0
    assert db.execute(consulta).all() == antes


@pytest.mark.parametrize(
    "caso",
    ["clase-inactiva", "entrenador-inactivo", "solape-semanal", "solape-por-reserva"],
)
def test_rechaza_conflictos(client, db, datos_reasignacion, caso):
    clase, original, sustituto, reservas = datos_reasignacion
    if caso == "clase-inactiva":
        clase.activa = False
    elif caso == "entrenador-inactivo":
        sustituto.activo = False
    else:
        otra = Clase(
            nombre="Yoga",
            entrenador_id=sustituto.id,
            dia_semana=1 if caso == "solape-semanal" else 3,
            hora=time(10, 30),
            duracion_minutos=60,
            aforo_maximo=9,
        )
        db.add(otra)
        db.flush()
        if caso == "solape-por-reserva":
            futura = reservas[1]
            db.add(
                Inscripcion(
                    socio_id=futura.socio_id,
                    clase_id=otra.id,
                    fecha_clase=futura.fecha_clase,
                )
            )
    db.commit()

    respuesta = client.patch(f"/clases/{clase.id}", json={"entrenador_id": sustituto.id})

    assert respuesta.status_code == 409
    assert db.get(Clase, clase.id).entrenador_id == original.id


def test_la_transaccion_externa_puede_revertir_el_cambio(db, datos_reasignacion):
    clase, original, sustituto, _ = datos_reasignacion
    clase_id, original_id = clase.id, original.id

    reasignar_entrenador(db, clase_id, sustituto.id)

    assert db.get(Clase, clase_id).entrenador_id == sustituto.id
    db.rollback()
    assert db.get(Clase, clase_id).entrenador_id == original_id


def test_rechaza_recursos_o_datos_invalidos(client, datos_reasignacion):
    clase, _, sustituto, _ = datos_reasignacion
    ruta = f"/clases/{clase.id}"

    assert client.patch(
        "/clases/2147483647", json={"entrenador_id": sustituto.id}
    ).status_code == 404
    assert client.patch(ruta, json={"entrenador_id": 2_147_483_647}).status_code == 404
    assert client.patch(ruta, json={"entrenador_id": 0}).status_code == 422
    assert client.patch("/clases/0", json={"entrenador_id": sustituto.id}).status_code == 422
