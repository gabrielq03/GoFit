import pytest


def cuerpo(id_socio, **cambios):
    datos = {
        "socio_id": id_socio,
        "fecha_inicio": "2026-12-01",
        "fecha_fin": "2026-12-31",
        "precio": 30,
    }
    datos.update(cambios)
    return datos


def test_crear_membresia(client, socio):
    respuesta = client.post("/membresias", json=cuerpo(socio.id))
    assert respuesta.status_code == 201
    datos = respuesta.json()
    assert datos["socio_id"] == socio.id
    assert datos["fecha_inicio"] == "2026-12-01"
    assert datos["fecha_fin"] == "2026-12-31"
    assert datos["precio"] == "30.00"
    assert datos["cancelada"] is False
    assert datos["estado"] == "vigente"
    assert datos["vigente"] is True
    assert client.get(f"/membresias/{datos['id']}").json() == datos


def test_crear_membresia_socio_inexistente(client):
    respuesta = client.post("/membresias", json=cuerpo(999999))
    assert respuesta.status_code == 404
    assert respuesta.json()["detail"] == "Socio no encontrado"


@pytest.mark.parametrize("cambios,campo", [
    ({"precio": -1}, "precio"),
    ({"precio": 10.123}, "precio"),
    ({"socio_id": 0}, "socio_id"),
    ({"fecha_fin": "2026-11-30"}, "body"),
    ({"fecha_inicio": "no-es-fecha"}, "fecha_inicio"),
])
def test_crear_membresia_datos_invalidos(client, socio, cambios, campo):
    respuesta = client.post("/membresias", json=cuerpo(socio.id, **cambios))
    assert respuesta.status_code == 422
    assert campo in respuesta.json()["detail"][0]["loc"]


def test_crear_membresia_campo_extra(client, socio):
    respuesta = client.post("/membresias", json=cuerpo(socio.id, cancelada=True))
    assert respuesta.status_code == 422


def test_crear_membresia_falta_campo(client, socio):
    datos = cuerpo(socio.id)
    del datos["precio"]
    assert client.post("/membresias", json=datos).status_code == 422