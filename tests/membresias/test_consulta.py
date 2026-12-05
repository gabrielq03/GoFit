from datetime import date

import pytest

from app.membresias import service
from app.membresias.models import Membresia


@pytest.mark.parametrize("dia,cancelada,estado", [
    (1, False, "vigente"), (10, False, "vigente"), (31, False, "vigente"),
    (10, True, "cancelada"),
])
def test_vigencia_limites(dia, cancelada, estado):
    membresia = Membresia(fecha_inicio=date(2026, 12, 1), fecha_fin=date(2026, 12, 31),
                          cancelada=cancelada)
    assert service.estado_membresia(membresia, date(2026, 12, dia)) == estado


@pytest.mark.parametrize("hoy,estado", [
    (date(2026, 11, 30), "futura"), (date(2027, 1, 1), "vencida"),
])
def test_fuera_del_periodo(hoy, estado):
    membresia = Membresia(fecha_inicio=date(2026, 12, 1), fecha_fin=date(2026, 12, 31),
                          cancelada=False)
    assert service.estado_membresia(membresia, hoy) == estado


def test_consultar_y_listar(client, membresia):
    respuesta = client.get(f"/membresias/{membresia.id}")
    assert respuesta.status_code == 200
    datos = respuesta.json()
    assert datos["fecha_inicio"] == "2026-12-01"
    assert datos["fecha_fin"] == "2026-12-31"
    assert datos["estado"] == "vigente"
    assert datos["vigente"] is True
    assert datos["precio"] == "30.00"
    assert client.get("/membresias", params={"socio_id": membresia.socio_id}).json() == [datos]


def test_socio_sin_membresias(client, socio):
    assert client.get("/membresias", params={"socio_id": socio.id}).json() == []


def test_no_existen(client):
    assert client.get("/membresias/999999").status_code == 404
    assert client.get("/membresias?socio_id=999999").status_code == 404


def test_filtro_obligatorio_y_swagger(client):
    assert client.get("/membresias").status_code == 422
    paths = client.get("/openapi.json").json()["paths"]
    assert "get" in paths["/membresias"]
    assert "get" in paths["/membresias/{membresia_id}"]
    assert client.get("/docs").status_code == 200
