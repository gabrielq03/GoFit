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
        nombre="Yoga",
        entrenador_id=entrenador.id,
        dia_semana=1,
        hora=time(10),
        duracion_minutos=90,
        aforo_maximo=12,
    )

    db.add(ficha)
    db.commit()

    return ficha


def reservar(db, clase_id, *dias):

    socio = Socio(
        nombre="Leo",
        apellidos="Prueba",
        email=f"{uuid4().hex}@example.com",
    )

    db.add(socio)
    db.flush()

    for dia in dias:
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
        .order_by(Inscripcion.fecha_clase, Inscripcion.id)
    )

    return db.execute(consulta).all()


@pytest.mark.parametrize(
    ("hora_actual", "conservadas"),
    [
        (time(9, 59), 1),
        (time(10), 2),
        (time(10, 30), 2),
        (time(12), 2),
    ],
)
def test_cancelacion_segun_hora_local(
    client,
    db,
    clase,
    monkeypatch,
    hora_actual,
    conservadas,
):

    monkeypatch.setattr(
        service,
        "_ahora_local",
        lambda _: datetime.combine(HOY, hora_actual),
    )

    clase_id = clase.id

    reservar(db, clase_id, -7, 0, 7, 14)
    reservar(db, clase_id, 7)

    antes = reservas(db, clase_id)

    ruta = f"/clases/{clase_id}"

    ficha = client.get(ruta).json()

    respuesta = client.delete(ruta)

    assert respuesta.status_code == 204
    assert respuesta.content == b""

    assert client.get(ruta).json() == (
        ficha | {"activa": False}
    )

    assert reservas(db, clase_id) == antes[:conservadas]

    repetida = client.delete(ruta)

    assert repetida.status_code == 204
    assert repetida.content == b""

    assert reservas(db, clase_id) == antes[:conservadas]


def test_cancelar_sin_reservas_actualiza_listados(client, clase):

    clase_id = clase.id

    filtros = {
        "entrenador_id": clase.entrenador_id,
    }

    assert client.delete(
        f"/clases/{clase_id}"
    ).status_code == 204

    activas = client.get(
        "/clases",
        params=filtros,
    )

    inactivas = client.get(
        "/clases",
        params=filtros | {"estado": "inactiva"},
    )

    assert activas.json() == []

    assert [
        fila["id"] for fila in inactivas.json()
    ] == [clase_id]


def test_conserva_reservas_de_otra_clase(client, db, clase):

    otra = Clase(
        nombre="Pilates",
        entrenador_id=clase.entrenador_id,
        dia_semana=1,
        hora=time(12),
        aforo_maximo=8,
    )

    db.add(otra)
    db.commit()

    reservar(db, clase.id, 7)
    reservar(db, otra.id, 7)

    antes = reservas(db, otra.id)

    assert client.delete(
        f"/clases/{clase.id}"
    ).status_code == 204

    assert reservas(db, clase.id) == []
    assert reservas(db, otra.id) == antes

    assert client.get(
        f"/clases/{otra.id}"
    ).json()["activa"] is True


@pytest.mark.parametrize(
    "valor",
    ["0", "-1", "abc", "2147483648"],
)
def test_id_invalido(client, valor):

    respuesta = client.delete(f"/clases/{valor}")

    assert respuesta.status_code == 422


def test_clase_inexistente(client):

    respuesta = client.delete("/clases/2147483647")

    assert respuesta.status_code == 404


def test_cancelacion_dentro_de_una_baja(db, clase):

    clase_id = clase.id
    entrenador_id = clase.entrenador_id

    reservar(db, clase_id, 7)

    antes = reservas(db, clase_id)

    entrenador = db.get(
        Entrenador,
        entrenador_id,
        with_for_update=True,
    )

    entrenador.activo = False

    service.cancelar_clase(db, clase_id)

    assert db.get(Clase, clase_id).activa is False
    assert reservas(db, clase_id) == []

    db.rollback()

    assert db.get(Entrenador, entrenador_id).activo is True
    assert db.get(Clase, clase_id).activa is True
    assert reservas(db, clase_id) == antes


def test_fallo_al_confirmar_recupera_clase_y_reservas(
    client,
    db,
    clase,
    monkeypatch,
):

    clase_id = clase.id

    reservar(db, clase_id, 7)

    antes = reservas(db, clase_id)

    def fallar_commit():

        assert db.scalar(
            select(Clase.activa).where(Clase.id == clase_id)
        ) is False

        assert reservas(db, clase_id) == []

        raise SQLAlchemyError("Fallo simulado")

    monkeypatch.setattr(db, "commit", fallar_commit)

    with pytest.raises(SQLAlchemyError, match="Fallo simulado"):
        client.delete(f"/clases/{clase_id}")

    assert client.get(
        f"/clases/{clase_id}"
    ).json()["activa"] is True

    assert reservas(db, clase_id) == antes
