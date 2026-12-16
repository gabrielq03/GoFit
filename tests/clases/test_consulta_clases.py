from datetime import time
from uuid import uuid4

import pytest
from sqlalchemy import func, select

from app.clases.models import Clase
from app.entrenadores.models import Entrenador


@pytest.fixture
def entrenadores_horario(db):
    ana = Entrenador(
        nombre="Ana",
        apellidos="García",
        email=f"horario-{uuid4().hex}@example.com",
    )
    bruno = Entrenador(
        nombre="Bruno",
        apellidos="Ruiz",
        email=f"horario-{uuid4().hex}@example.com",
    )
    db.add_all([ana, bruno])
    db.flush()
    return ana, bruno


@pytest.fixture
def horario(db, entrenadores_horario):
    ana, bruno = entrenadores_horario
    datos = [
        ("martes", ana, 2, time(8), True),
        ("tarde", ana, 1, time(18), True),
        ("primera", ana, 1, time(10), True),
        ("segunda", bruno, 1, time(10), True),
        ("inactiva", ana, 1, time(12), False),
        ("inactiva_martes", ana, 2, time(11), False),
        ("inactiva_otro", bruno, 1, time(16), False),
    ]
    clases = {
        nombre: Clase(
            nombre=nombre,
            entrenador_id=entrenador.id,
            dia_semana=dia_semana,
            hora=hora,
            duracion_minutos=60,
            aforo_maximo=12,
            activa=activa,
        )
        for nombre, entrenador, dia_semana, hora, activa in datos
    }
    db.add_all(clases.values())
    db.flush()
    return clases


@pytest.mark.parametrize(
    ("params", "orden"),
    [
        pytest.param({}, ["primera", "segunda", "tarde", "martes"], id="por-defecto"),
        pytest.param(
            {"estado": "activa"}, ["primera", "segunda", "tarde", "martes"], id="activas"
        ),
        pytest.param(
            {"estado": "inactiva"},
            ["inactiva", "inactiva_otro", "inactiva_martes"],
            id="inactivas",
        ),
        pytest.param(
            {"estado": "todas"},
            ["primera", "segunda", "inactiva", "inactiva_otro", "tarde", "martes", "inactiva_martes"],
            id="todas",
        ),
    ],
)
def test_consultar_horario_filtra_por_estado_y_ordena(client, horario, params, orden):
    respuesta = client.get("/clases", params=params)

    assert respuesta.status_code == 200
    ids_del_fixture = {clase.id for clase in horario.values()}
    ids_obtenidos = [ficha["id"] for ficha in respuesta.json() if ficha["id"] in ids_del_fixture]
    assert ids_obtenidos == [horario[nombre].id for nombre in orden]


def test_consultar_horario_combina_dia_entrenador_y_estado(client, horario):
    esperada = horario["inactiva"]

    respuesta = client.get(
        "/clases",
        params={
            "dia_semana": 1,
            "entrenador_id": esperada.entrenador_id,
            "estado": "inactiva",
        },
    )

    assert respuesta.status_code == 200
    assert [ficha["id"] for ficha in respuesta.json()] == [esperada.id]


def test_consultar_horario_devuelve_lista_vacia(client, horario):
    entrenador_id = horario["primera"].entrenador_id

    respuesta = client.get(
        "/clases", params={"dia_semana": 5, "entrenador_id": entrenador_id, "estado": "todas"}
    )

    assert respuesta.status_code == 200
    assert respuesta.json() == []


@pytest.mark.parametrize("nombre", ["primera", "inactiva"])
def test_consultar_ficha_incluye_entrenador(client, horario, entrenadores_horario, nombre):
    clase = horario[nombre]
    entrenador, _ = entrenadores_horario

    respuesta = client.get(f"/clases/{clase.id}")

    assert respuesta.status_code == 200
    assert respuesta.json() == {
        "id": clase.id,
        "nombre": clase.nombre,
        "entrenador_id": entrenador.id,
        "dia_semana": clase.dia_semana,
        "hora": clase.hora.isoformat(),
        "duracion_minutos": 60,
        "aforo_maximo": 12,
        "descripcion": None,
        "activa": clase.activa,
        "entrenador": {
            "id": entrenador.id,
            "nombre": entrenador.nombre,
            "apellidos": entrenador.apellidos,
        },
    }


def test_consultar_ficha_inexistente_devuelve_404(client, db, horario):
    id_inexistente = db.scalar(select(func.max(Clase.id))) + 1

    respuesta = client.get(f"/clases/{id_inexistente}")

    assert respuesta.status_code == 404
    assert respuesta.json() == {"detail": "Clase no encontrada"}


@pytest.mark.parametrize(
    "ruta",
    [
        "/clases?estado=cancelada",
        "/clases?dia_semana=0",
        "/clases?dia_semana=8",
        "/clases?dia_semana=lunes",
        "/clases?entrenador_id=0",
        "/clases?entrenador_id=abc",
        "/clases?entrenador_id=2147483648",
        "/clases/0",
        "/clases/-1",
        "/clases/abc",
        "/clases/1.5",
        "/clases/2147483648",
    ],
)
def test_consulta_rechaza_parametro_invalido(client, ruta):
    assert client.get(ruta).status_code == 422
