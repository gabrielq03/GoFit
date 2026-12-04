from datetime import datetime
from decimal import Decimal

import pytest
from pydantic import ValidationError
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from app.membresias import service
from app.membresias.schemas import MembresiaUpdate


FECHAS = {"fecha_inicio": "2026-12-01", "fecha_fin": "2026-12-15"}


@pytest.mark.parametrize("precio", ["-0.01", None, "NaN", "Infinity", "100000000", "1.001"])
def test_precio_invalido_no_modifica(client, db, membresia, precio):
    url = f"/membresias/{membresia.id}"
    antes = client.get(url).json()
    assert client.put(url, json=FECHAS | {"precio": precio}).status_code == 422
    db.expire_all()
    assert client.get(url).json() == antes


@pytest.mark.parametrize("precio", ["0", "25.50", "99999999.99"])
def test_precio_valido_persiste(client, db, membresia, precio):
    url = f"/membresias/{membresia.id}"
    respuesta = client.put(url, json=FECHAS | {"precio": precio})
    assert respuesta.status_code == 200
    db.expire_all()
    assert Decimal(client.get(url).json()["precio"]) == Decimal(precio)


def test_decimal_y_omision():
    assert MembresiaUpdate(**FECHAS, precio="0.10").precio == Decimal("0.10")
    assert "precio" not in MembresiaUpdate(**FECHAS).model_fields_set
    with pytest.raises(ValidationError):
        MembresiaUpdate(**FECHAS, precio=None)


@pytest.mark.parametrize("metodo,ruta,datos", [
    ("get", "/membresias/999999", None),
    ("put", "/membresias/999999", FECHAS),
    ("post", "/membresias/999999/cancelar", {"fecha_cancelacion": "2026-12-15"}),
])
def test_no_existe(client, metodo, ruta, datos):
    respuesta = client.request(metodo, ruta, json=datos)
    assert respuesta.status_code == 404
    assert respuesta.json() == {"detail": "Membresía no encontrada"}


@pytest.mark.parametrize("error", [SQLAlchemyError("SQL interno secreto"), RuntimeError("credencial ficticia")])
@pytest.mark.parametrize("metodo,ruta,datos,funcion", [
    ("get", "/membresias?socio_id=1", None, "listar_membresias"),
    ("get", "/membresias/1", None, "obtener_membresia"),
    ("put", "/membresias/1", FECHAS, "editar_membresia"),
    ("post", "/membresias/1/cancelar", {"fecha_cancelacion": "2026-12-15"}, "cancelar_membresia"),
])
def test_error_generico(client, monkeypatch, metodo, ruta, datos, funcion, error):
    def fallo(*args, **kwargs):
        raise error
    monkeypatch.setattr(service, funcion, fallo)
    respuesta = client.request(metodo, ruta, json=datos)
    assert respuesta.status_code == 500
    assert set(respuesta.json()) == {"detail"}
    assert str(error) not in respuesta.text
    assert "Error al" in respuesta.json()["detail"]


def test_fallo_commit_revierte(db, membresia, monkeypatch):
    membresia_id = membresia.id
    inicio, fin, precio = membresia.fecha_inicio, membresia.fecha_fin, membresia.precio
    def fallo():
        raise SQLAlchemyError("fallo simulado al confirmar")
    monkeypatch.setattr(db, "commit", fallo)
    with pytest.raises(SQLAlchemyError):
        service.editar_membresia(db, membresia_id, MembresiaUpdate(**FECHAS, precio="1"),
                                 datetime(2026, 12, 10, 12))
    guardada = service.obtener_membresia(db, membresia_id)
    assert (guardada.fecha_inicio, guardada.fecha_fin, guardada.precio) == (inicio, fin, precio)


@pytest.mark.parametrize("cambio", [
    "precio = -1", "fecha_fin = '2026-11-30'",
    "cancelada = false, fecha_cancelacion = '2026-12-15'",
    "cancelada = true, fecha_cancelacion = '2027-01-01'",
])
def test_restricciones_postgresql(db, membresia, cambio):
    with pytest.raises(IntegrityError), db.begin_nested():
        # Fragmentos constantes de la parametrización; ID siempre enlazado.
        db.execute(text(f"UPDATE gofit.membresias SET {cambio} WHERE id = :id"),
                   {"id": membresia.id})


def test_swagger_contrato_completo(client):
    paths = client.get("/openapi.json").json()["paths"]
    for ruta, metodo in [("/membresias", "get"), ("/membresias/{membresia_id}", "get"),
                         ("/membresias/{membresia_id}", "put"), ("/membresias/{membresia_id}/cancelar", "post")]:
        endpoint = paths[ruta][metodo]
        assert endpoint["summary"] and endpoint["description"]
        assert {"200", "404", "422", "500"} <= set(endpoint["responses"])
