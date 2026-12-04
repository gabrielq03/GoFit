from datetime import date
from decimal import Decimal

import pytest
from pydantic import ValidationError

from app.membresias.models import Membresia
from app.membresias.schemas import MembresiaUpdate
from app.socios.models import Socio


def test_schema_fechas():
    with pytest.raises(ValidationError):
        MembresiaUpdate(fecha_inicio="2026-12-10", fecha_fin="2026-12-01")


@pytest.mark.parametrize("inicio,fin,codigo", [
    ("2026-12-01", "2026-12-31", 200),
    ("2026-12-02", "2026-12-30", 200),
    ("2026-12-02", "2026-12-01", 422),
])
def test_editar_persistencia(client, db, membresia, inicio, fin, codigo):
    url = f"/membresias/{membresia.id}"
    antes = client.get(url).json()
    respuesta = client.put(url, json={"fecha_inicio": inicio, "fecha_fin": fin})
    assert respuesta.status_code == codigo
    db.expire_all()
    despues = client.get(url).json()
    if codigo == 200:
        assert despues["fecha_inicio"] == inicio
        assert despues["fecha_fin"] == fin
        assert despues["socio_id"] == antes["socio_id"]
        assert despues["precio"] == antes["precio"]
    else:
        assert despues == antes


@pytest.mark.parametrize("inicio,fin,codigo", [
    ("2026-12-15", "2027-01-05", 409),
    ("2026-11-01", "2027-02-01", 409),
    ("2027-01-05", "2027-01-10", 409),
    ("2026-12-01", "2027-01-01", 409),
    ("2027-01-31", "2027-02-10", 409),
    ("2026-12-01", "2026-12-31", 200),
    ("2027-02-01", "2027-02-10", 200),
])
def test_solapes(client, db, membresia, inicio, fin, codigo):
    db.add(Membresia(socio_id=membresia.socio_id, fecha_inicio=date(2027, 1, 1),
                     fecha_fin=date(2027, 1, 31), precio=Decimal("20")))
    db.commit()
    url = f"/membresias/{membresia.id}"
    antes = client.get(url).json()
    assert client.put(url, json={"fecha_inicio": inicio, "fecha_fin": fin}).status_code == codigo
    if codigo != 200:
        db.expire_all()
        assert client.get(url).json() == antes


def test_otro_socio_y_cancelada_no_interfieren(client, db, membresia):
    otro = Socio(nombre="Luis", apellidos="Prueba", email="luis.us04@example.com")
    db.add(otro)
    db.flush()
    for socio_id, cancelada in [(otro.id, False), (membresia.socio_id, True)]:
        db.add(Membresia(socio_id=socio_id, fecha_inicio=date(2026, 12, 1),
                         fecha_fin=date(2026, 12, 31), precio=Decimal("20"), cancelada=cancelada))
    db.commit()
    assert client.put(f"/membresias/{membresia.id}", json={
        "fecha_inicio": "2026-12-01", "fecha_fin": "2026-12-31",
    }).status_code == 200


def test_no_permite_cambiar_socio(client, membresia):
    assert client.put(f"/membresias/{membresia.id}", json={
        "fecha_inicio": "2026-12-01", "fecha_fin": "2026-12-31", "socio_id": 9,
    }).status_code == 422
