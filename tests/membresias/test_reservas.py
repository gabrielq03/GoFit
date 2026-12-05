from datetime import date, datetime, time

import pytest
from sqlalchemy import select

from app.clases.models import Clase, Entrenador
from app.inscripciones.models import Inscripcion
from app.inscripciones import service as inscripciones_service
from app.membresias import service
from app.membresias.models import Membresia
from app.main import app
from app.socios.models import Socio


@pytest.fixture
def reservas(db, membresia):
    entrenador = Entrenador(nombre="Luis", apellidos="Prueba", email="entrenador.us04@example.com")
    db.add(entrenador)
    db.flush()
    clase = Clase(entrenador_id=entrenador.id, nombre="Yoga", dia_semana=1,
                   hora=time(18), aforo_maximo=10)
    db.add(clase)
    db.flush()
    reservas = [Inscripcion(socio_id=membresia.socio_id, clase_id=clase.id,
                             fecha_clase=date(2026, 12, dia)) for dia in (7, 10, 14, 21, 28)]
    db.add_all(reservas)
    db.commit()
    return reservas


@pytest.fixture(autouse=True)
def reloj():
    app.dependency_overrides[service.momento_actual] = lambda: datetime(2026, 12, 10, 12)
    yield
    app.dependency_overrides.pop(service.momento_actual, None)


@pytest.mark.parametrize("operacion", ["editar", "cancelar"])
def test_solo_futuras_descubiertas(client, db, membresia, reservas, operacion):
    url = f"/membresias/{membresia.id}"
    if operacion == "editar":
        respuesta = client.put(url, json={"fecha_inicio": "2026-12-01", "fecha_fin": "2026-12-15"})
    else:
        respuesta = client.post(url + "/cancelar", json={"fecha_cancelacion": "2026-12-15"})
    assert respuesta.status_code == 200
    db.expire_all()
    assert [r.cancelada for r in reservas] == [False, False, False, True, True]
    assert len(list(db.scalars(select(Inscripcion)))) == 5
    assert inscripciones_service.plazas_disponibles(db, reservas[0].clase_id, date(2026, 12, 21)) == 10
    assert inscripciones_service.plazas_disponibles(db, reservas[0].clase_id, date(2026, 12, 14)) == 9
    assert db.get(Clase, reservas[0].clase_id).aforo_maximo == 10


def test_otra_membresia_y_otro_socio(client, db, membresia, reservas):
    # Otra cobertura original legítima; al mover el inicio solo pierde cobertura el día 14.
    otra = Membresia(socio_id=membresia.socio_id, fecha_inicio=date(2027, 1, 1),
                     fecha_fin=date(2027, 1, 31), precio=30)
    otro = Socio(nombre="Otro", apellidos="Socio", email="otro.us04@example.com")
    db.add_all([otra, otro])
    db.flush()
    cubierta = Inscripcion(socio_id=membresia.socio_id, clase_id=reservas[0].clase_id,
                           fecha_clase=date(2027, 1, 7))
    ajena = Inscripcion(socio_id=otro.id, clase_id=reservas[0].clase_id, fecha_clase=date(2026, 12, 14))
    db.add_all([cubierta, ajena])
    reservas[-1].cancelada = True
    db.commit()
    assert client.put(f"/membresias/{membresia.id}", json={
        "fecha_inicio": "2026-12-20", "fecha_fin": "2026-12-31",
    }).status_code == 200
    db.expire_all()
    assert cubierta.cancelada is False
    assert ajena.cancelada is False
    assert [r.cancelada for r in reservas] == [False, True, True, False, True]


def test_cobertura_alternativa_en_datos_heredados(client, db, membresia, reservas):
    # La cancelación debe tolerar solapes heredados sin quitar reservas aún cubiertas.
    db.add(Membresia(socio_id=membresia.socio_id, fecha_inicio=date(2026, 12, 20),
                     fecha_fin=date(2026, 12, 31), precio=30))
    db.commit()
    assert client.post(f"/membresias/{membresia.id}/cancelar", json={"fecha_cancelacion": "2026-12-15"}).status_code == 200
    db.expire_all()
    assert all(not r.cancelada for r in reservas)


@pytest.mark.parametrize("hora,cancelar_hoy", [(time(11), False), (time(12), False), (time(18), True)])
def test_clase_de_hoy_segun_hora(client, db, membresia, reservas, hora, cancelar_hoy):
    db.get(Clase, reservas[0].clase_id).hora = hora
    db.commit()
    assert client.post(f"/membresias/{membresia.id}/cancelar", json={"fecha_cancelacion": "2026-12-09"}).status_code == 200
    db.expire_all()
    assert reservas[0].cancelada is False
    assert reservas[1].cancelada is cancelar_hoy


def test_ampliacion_y_reserva_previamente_sin_cobertura(client, db, membresia, reservas):
    sin_cobertura = Inscripcion(socio_id=membresia.socio_id, clase_id=reservas[0].clase_id,
                                fecha_clase=date(2027, 2, 1))
    db.add(sin_cobertura)
    db.commit()
    assert client.put(f"/membresias/{membresia.id}", json={
        "fecha_inicio": "2026-12-01", "fecha_fin": "2027-01-15",
    }).status_code == 200
    db.expire_all()
    assert all(not r.cancelada for r in reservas)
    assert sin_cobertura.cancelada is False


@pytest.mark.parametrize("operacion", ["editar", "cancelar"])
def test_rollback_real_tras_cancelar_una_reserva(client, db, membresia, reservas, monkeypatch, operacion):
    url = f"/membresias/{membresia.id}"
    antes = client.get(url).json()
    original = inscripciones_service.cancelar_inscripcion
    def fallo(inscripcion):
        original(inscripcion)
        db.flush()  # La escritura ya llegó a PostgreSQL: el rollback debe deshacerla.
        raise RuntimeError("fallo simulado después de escribir")
    monkeypatch.setattr(inscripciones_service, "cancelar_inscripcion", fallo)
    if operacion == "editar":
        respuesta = client.put(url, json={"fecha_inicio": "2026-12-01", "fecha_fin": "2026-12-15"})
    else:
        respuesta = client.post(url + "/cancelar", json={"fecha_cancelacion": "2026-12-15"})
    assert respuesta.status_code == 500
    assert "fallo simulado" not in respuesta.text
    db.expire_all()
    assert client.get(url).json() == antes
    assert all(not r.cancelada for r in reservas)


def test_repeticion_no_cancela_dos_veces(client, db, membresia, reservas, monkeypatch):
    original = inscripciones_service.cancelar_inscripcion
    llamadas = []
    def registrar(inscripcion):
        llamadas.append(inscripcion.id)
        return original(inscripcion)
    monkeypatch.setattr(inscripciones_service, "cancelar_inscripcion", registrar)
    for _ in range(2):
        assert client.post(f"/membresias/{membresia.id}/cancelar", json={"fecha_cancelacion": "2026-12-15"}).status_code == 200
    assert len(llamadas) == len(set(llamadas)) == 2


def test_cancelacion_compartida_idempotente():
    inscripcion = Inscripcion(cancelada=False)
    assert inscripciones_service.cancelar_inscripcion(inscripcion) is True
    assert inscripciones_service.cancelar_inscripcion(inscripcion) is False
