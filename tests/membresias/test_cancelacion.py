from datetime import date

import pytest
from sqlalchemy import select

from app.membresias import service
from app.membresias.models import Membresia


def test_cancelacion_programada_e_historial(client, db, membresia):
    membresia_id = membresia.id
    url = f"/membresias/{membresia_id}"
    datos = {"fecha_cancelacion": "2026-12-15"}
    respuesta = client.post(url + "/cancelar", json=datos)
    assert respuesta.status_code == 200
    assert respuesta.json()["fecha_cancelacion"] == "2026-12-15"
    assert respuesta.json()["fecha_fin"] == "2026-12-31"
    assert respuesta.json()["cancelada"] is True
    assert respuesta.json()["vigente"] is True
    assert respuesta.json()["estado"] == "vigente"
    db.expire_all()
    guardada = db.get(Membresia, membresia_id)
    assert guardada.fecha_cancelacion == date(2026, 12, 15)
    assert guardada.socio_id == membresia.socio_id
    assert service.estado_membresia(guardada, date(2026, 12, 15)) == "vigente"
    assert service.estado_membresia(guardada, date(2026, 12, 16)) == "cancelada"
    assert service.cubre_fecha(guardada, date(2026, 12, 16)) is False
    assert client.post(url + "/cancelar", json=datos).json() == respuesta.json()
    assert len(list(db.scalars(select(Membresia)))) == 1
    assert client.post(url + "/cancelar", json={"fecha_cancelacion": "2026-12-14"}).status_code == 409


@pytest.mark.parametrize("fecha", ["2026-11-30", "2027-01-01", "no-fecha", None])
def test_cancelacion_invalida_no_cambia(client, db, membresia, fecha):
    url = f"/membresias/{membresia.id}"
    antes = client.get(url).json()
    assert client.post(url + "/cancelar", json={"fecha_cancelacion": fecha}).status_code == 422
    db.expire_all()
    assert client.get(url).json() == antes


def test_cancelar_antes_inicio_y_retroactiva(client, db, membresia):
    url = f"/membresias/{membresia.id}"
    # Se puede programar antes del inicio, pero el fin efectivo debe estar en el periodo.
    assert client.put(url, json={"fecha_inicio": "2026-12-20", "fecha_fin": "2026-12-31"}).status_code == 200
    respuesta = client.post(url + "/cancelar", json={"fecha_cancelacion": "2026-12-20"})
    assert respuesta.json()["estado"] == "futura"
    assert respuesta.json()["vigente"] is False


def test_cancelacion_retroactiva(client, membresia):
    respuesta = client.post(f"/membresias/{membresia.id}/cancelar", json={"fecha_cancelacion": "2026-12-01"})
    assert respuesta.status_code == 200
    assert respuesta.json()["estado"] == "cancelada"


def test_periodo_cancelado_efectivo_cuenta_para_solape(client, db, membresia):
    assert client.post(f"/membresias/{membresia.id}/cancelar", json={"fecha_cancelacion": "2026-12-15"}).status_code == 200
    otra = Membresia(socio_id=membresia.socio_id, fecha_inicio=date(2027, 1, 1),
                     fecha_fin=date(2027, 1, 31), precio=20)
    db.add(otra)
    db.commit()
    url = f"/membresias/{otra.id}"
    assert client.put(url, json={"fecha_inicio": "2026-12-15", "fecha_fin": "2027-01-31"}).status_code == 409
    assert client.put(url, json={"fecha_inicio": "2026-12-16", "fecha_fin": "2027-01-31"}).status_code == 200


def test_no_editar_cancelada(client, membresia):
    url = f"/membresias/{membresia.id}"
    assert client.post(url + "/cancelar", json={"fecha_cancelacion": "2026-12-15"}).status_code == 200
    assert client.put(url, json={"fecha_inicio": "2026-12-01", "fecha_fin": "2026-12-31"}).status_code == 409
