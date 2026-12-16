from concurrent.futures import ThreadPoolExecutor
from datetime import date, time, timedelta
from threading import Barrier
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete, func, select, update
from sqlalchemy.orm import Session

from app.clases.models import Clase
from app.core.database import get_db
from app.entrenadores.models import Entrenador
from app.inscripciones.models import Inscripcion
from app.main import app
from app.socios.models import Socio


@pytest.fixture
def datos_entrenador():
    return {
        "nombre": "  Lucía ",
        "apellidos": "Ramos",
        "email": f"entrenador-{uuid4().hex}@example.com",
    }


@pytest.mark.parametrize("opcionales", [{}, {"especialidad": "Pilates"}])
def test_alta_guarda_ficha_activa(client, db, datos_entrenador, opcionales):
    respuesta = client.post("/entrenadores", json=datos_entrenador | opcionales)
    assert respuesta.status_code == 201

    ficha = respuesta.json()
    assert ficha["id"] > 0
    assert ficha == {
        "id": ficha["id"],
        "nombre": "Lucía",
        "apellidos": "Ramos",
        "email": datos_entrenador["email"],
        "especialidad": opcionales.get("especialidad"),
        "activo": True,
    }

    guardado = db.get(Entrenador, ficha["id"], populate_existing=True)
    assert guardado is not None
    assert guardado.email == datos_entrenador["email"]
    assert guardado.especialidad == opcionales.get("especialidad")
    assert guardado.activo is True


@pytest.mark.parametrize("activo", [True, False], ids=["activo", "inactivo"])
def test_correo_duplicado_conserva_ficha_original(client, db, datos_entrenador, activo):
    alta = client.post("/entrenadores", json=datos_entrenador)
    assert alta.status_code == 201
    entrenador_id = alta.json()["id"]

    original = db.get(Entrenador, entrenador_id)
    assert original is not None
    original.activo = activo
    db.commit()

    duplicado = client.post(
        "/entrenadores", json=datos_entrenador | {"nombre": "Otra ficha"}
    )
    assert duplicado.status_code == 409
    assert duplicado.json() == {
        "detail": "Ya existe un entrenador con ese correo electrónico"
    }

    fichas = db.scalars(
        select(Entrenador).where(Entrenador.email == datos_entrenador["email"])
    ).all()
    assert [(ficha.id, ficha.nombre, ficha.activo) for ficha in fichas] == [
        (entrenador_id, "Lucía", activo)
    ]


@pytest.mark.parametrize("campo", ["nombre", "apellidos", "email"])
def test_rechaza_campo_obligatorio_ausente(client, datos_entrenador, campo):
    datos_entrenador.pop(campo)
    assert client.post("/entrenadores", json=datos_entrenador).status_code == 422


@pytest.mark.parametrize(
    ("campo", "valor"),
    [
        pytest.param("nombre", "   ", id="nombre-vacio"),
        pytest.param("apellidos", "   ", id="apellidos-vacios"),
        pytest.param("email", "sin-arroba", id="correo-invalido"),
        pytest.param("nombre", "a" * 101, id="nombre-largo"),
        pytest.param("apellidos", "a" * 101, id="apellidos-largos"),
        pytest.param("email", f"{'a' * 64}@{'b' * 63}.{'c' * 24}.com", id="correo-largo"),
        pytest.param("especialidad", "a" * 101, id="especialidad-larga"),
        pytest.param("id", 1, id="id-en-el-cuerpo"),
        pytest.param("activo", False, id="estado-en-el-cuerpo"),
    ],
)
def test_rechaza_datos_invalidos(client, datos_entrenador, campo, valor):
    respuesta = client.post("/entrenadores", json=datos_entrenador | {campo: valor})
    assert respuesta.status_code == 422


def test_altas_concurrentes_guardan_una_sola_ficha(
    postgres_engine, datos_entrenador, monkeypatch
):
    barrera = Barrier(2, timeout=10)
    correo = datos_entrenador["email"]

    def get_db_concurrente():
        # Las dos solicitudes llegan con sesiones independientes.
        with Session(postgres_engine) as session:
            barrera.wait()
            yield session

    monkeypatch.setitem(app.dependency_overrides, get_db, get_db_concurrente)
    try:
        with TestClient(app) as cliente, ThreadPoolExecutor(max_workers=2) as pool:
            solicitudes = [
                pool.submit(cliente.post, "/entrenadores", json=datos_entrenador)
                for _ in range(2)
            ]
            codigos = [solicitud.result().status_code for solicitud in solicitudes]

        assert sorted(codigos) == [201, 409]
        with postgres_engine.connect() as connection:
            consulta = select(func.count()).select_from(Entrenador)
            total = connection.scalar(consulta.where(Entrenador.email == correo))
        assert total == 1
    finally:
        # Las solicitudes confirman en sesiones distintas. Limpiamos la ficha creada.
        with postgres_engine.begin() as connection:
            connection.execute(delete(Entrenador).where(Entrenador.email == correo))

@pytest.fixture
def fichas_listado_entrenadores(db, datos_entrenador):
    datos = [
        ("Zoe", True, "Pilates"),
        ("Ana", False, None),
        ("Mario", True, None),
    ]
    entrenadores = [
        Entrenador(
            nombre=nombre,
            apellidos=datos_entrenador["apellidos"],
            email=f"{indice}-{datos_entrenador['email']}",
            especialidad=especialidad,
            activo=activo,
        )
        for indice, (nombre, activo, especialidad) in enumerate(datos)
    ]
    db.add_all(entrenadores)
    db.flush()

    return [
        {
            "id": entrenador.id,
            "nombre": entrenador.nombre,
            "apellidos": entrenador.apellidos,
            "email": entrenador.email,
            "especialidad": entrenador.especialidad,
            "activo": entrenador.activo,
        }
        for entrenador in sorted(entrenadores, key=lambda entrenador: entrenador.id)
    ]


def test_listado_completo_ordenado_por_id(client, fichas_listado_entrenadores):
    respuesta = client.get("/entrenadores")

    assert respuesta.status_code == 200
    assert respuesta.json() == fichas_listado_entrenadores


@pytest.mark.parametrize("activo", [True, False], ids=["activos", "inactivos"])
def test_listado_filtra_por_estado(client, fichas_listado_entrenadores, activo):
    respuesta = client.get("/entrenadores", params={"activo": str(activo).lower()})

    assert respuesta.status_code == 200
    assert respuesta.json() == [
        ficha for ficha in fichas_listado_entrenadores if ficha["activo"] is activo
    ]


def test_listado_rechaza_filtro_invalido(client):
    respuesta = client.get("/entrenadores", params={"activo": "invalido"})

    assert respuesta.status_code == 422
    assert respuesta.json()["detail"][0]["loc"] == ["query", "activo"]


def test_listado_sin_entrenadores(client):
    respuesta = client.get("/entrenadores")

    assert respuesta.status_code == 200
    assert respuesta.json() == []


def test_filtro_sin_coincidencias(client, db, datos_entrenador):
    db.add(Entrenador(**(datos_entrenador | {"activo": True})))
    db.flush()

    respuesta = client.get("/entrenadores", params={"activo": "false"})

    assert respuesta.status_code == 200
    assert respuesta.json() == []

@pytest.mark.parametrize("activo", [True, False], ids=["activo", "inactivo"])
def test_consultar_entrenador_por_id(client, fichas_listado_entrenadores, activo):
    ficha = next(
        ficha for ficha in fichas_listado_entrenadores if ficha["activo"] is activo
    )

    respuesta = client.get(f"/entrenadores/{ficha['id']}")

    assert respuesta.status_code == 200
    assert respuesta.json() == ficha


def test_consultar_entrenador_inexistente(client, fichas_listado_entrenadores):
    id_inexistente = fichas_listado_entrenadores[-1]["id"] + 1

    respuesta = client.get(f"/entrenadores/{id_inexistente}")

    assert respuesta.status_code == 404
    assert respuesta.json() == {"detail": "Entrenador no encontrado"}


@pytest.mark.parametrize("entrenador_id", ["abc", "0", "-1", "1.5"])
def test_consultar_entrenador_rechaza_id_invalido(client, entrenador_id):
    respuesta = client.get(f"/entrenadores/{entrenador_id}")

    assert respuesta.status_code == 422
    assert respuesta.json()["detail"][0]["loc"] == ["path", "id"]

@pytest.mark.parametrize("activo", [True, False], ids=["activo", "inactivo"])
def test_editar_entrenador_y_consultar(client, fichas_listado_entrenadores, activo):
    ficha = next(
        ficha for ficha in fichas_listado_entrenadores if ficha["activo"] is activo
    )
    ruta = f"/entrenadores/{ficha['id']}"
    cambios = {
        "nombre": "  Irene  ",
        "apellidos": "Santos",
        "email": f"editado-{uuid4().hex}@example.com",
        "especialidad": "Yoga",
    }
    esperada = ficha | cambios | {"nombre": "Irene"}

    respuesta = client.put(ruta, json=cambios)

    assert respuesta.status_code == 200
    assert respuesta.json() == esperada

    consulta = client.get(ruta)
    assert consulta.status_code == 200
    assert consulta.json() == esperada


@pytest.mark.parametrize("opcional", [{}, {"especialidad": None}], ids=["omitida", "null"])
def test_editar_conserva_correo_propio_y_quita_especialidad(
    client, fichas_listado_entrenadores, opcional
):
    ficha = next(ficha for ficha in fichas_listado_entrenadores if ficha["especialidad"])
    ruta = f"/entrenadores/{ficha['id']}"
    datos = {
        "nombre": ficha["nombre"],
        "apellidos": ficha["apellidos"],
        "email": ficha["email"],
    }

    respuesta = client.put(ruta, json=datos | opcional)

    assert respuesta.status_code == 200
    assert respuesta.json() == ficha | {"especialidad": None}
    assert client.get(ruta).json() == respuesta.json()


@pytest.mark.parametrize("activo", [True, False], ids=["activo", "inactivo"])
def test_editar_rechaza_correo_ajeno_y_conserva_la_ficha(
    client, db, fichas_listado_entrenadores, datos_entrenador, activo
):
    # Cerramos el SAVEPOINT de preparación antes del rollback del PUT.
    db.commit()
    ficha = fichas_listado_entrenadores[0]
    otra_ficha = next(
        otra for otra in fichas_listado_entrenadores[1:] if otra["activo"] is activo
    )
    ruta = f"/entrenadores/{ficha['id']}"
    cambios = datos_entrenador | {"email": otra_ficha["email"], "especialidad": "Yoga"}

    respuesta = client.put(ruta, json=cambios)

    assert respuesta.status_code == 409
    consulta = client.get(ruta)
    assert consulta.status_code == 200
    assert consulta.json() == ficha


def test_editar_entrenador_inexistente(
    client, fichas_listado_entrenadores, datos_entrenador
):
    id_inexistente = fichas_listado_entrenadores[-1]["id"] + 1

    respuesta = client.put(f"/entrenadores/{id_inexistente}", json=datos_entrenador)

    assert respuesta.status_code == 404
    assert respuesta.json() == {"detail": "Entrenador no encontrado"}


@pytest.mark.parametrize("entrenador_id", ["abc", "0", "-1", "1.5"])
def test_editar_rechaza_id_invalido(client, datos_entrenador, entrenador_id):
    respuesta = client.put(f"/entrenadores/{entrenador_id}", json=datos_entrenador)

    assert respuesta.status_code == 422
    assert respuesta.json()["detail"][0]["loc"] == ["path", "id"]


@pytest.mark.parametrize("campo", ["nombre", "apellidos", "email"])
def test_editar_exige_campos_obligatorios(
    client, fichas_listado_entrenadores, datos_entrenador, campo
):
    ficha = fichas_listado_entrenadores[0]
    datos_entrenador.pop(campo)

    respuesta = client.put(f"/entrenadores/{ficha['id']}", json=datos_entrenador)

    assert respuesta.status_code == 422
    assert respuesta.json()["detail"][0]["loc"] == ["body", campo]


@pytest.mark.parametrize(
    ("campo", "valor"),
    [
        ("nombre", "   "),
        ("email", "sin-arroba"),
        ("especialidad", "a" * 101),
        ("id", 1),
        ("activo", False),
    ],
)
def test_editar_rechaza_cuerpo_invalido(
    client, fichas_listado_entrenadores, datos_entrenador, campo, valor
):
    ficha = fichas_listado_entrenadores[0]

    respuesta = client.put(
        f"/entrenadores/{ficha['id']}", json=datos_entrenador | {campo: valor}
    )

    assert respuesta.status_code == 422
    assert respuesta.json()["detail"][0]["loc"] == ["body", campo]


@pytest.mark.parametrize("activo", [True, False], ids=["activo", "inactivo"])
def test_dar_de_baja_entrenador_y_consultar(client, fichas_listado_entrenadores, activo):
    ficha = next(
        ficha for ficha in fichas_listado_entrenadores if ficha["activo"] is activo
    )
    ruta = f"/entrenadores/{ficha['id']}"

    respuesta = client.delete(ruta)

    assert respuesta.status_code == 204
    assert respuesta.content == b""

    consulta = client.get(ruta)
    assert consulta.status_code == 200
    assert consulta.json() == ficha | {"activo": False}


def test_repetir_la_baja_devuelve_204(client, fichas_listado_entrenadores):
    ficha = fichas_listado_entrenadores[0]
    ruta = f"/entrenadores/{ficha['id']}"

    primera = client.delete(ruta)
    segunda = client.delete(ruta)

    assert primera.status_code == 204
    assert segunda.status_code == 204
    assert client.get(ruta).json() == ficha | {"activo": False}


def test_dar_de_baja_entrenador_inexistente(client, fichas_listado_entrenadores):
    id_inexistente = fichas_listado_entrenadores[-1]["id"] + 1

    respuesta = client.delete(f"/entrenadores/{id_inexistente}")

    assert respuesta.status_code == 404
    assert respuesta.json() == {"detail": "Entrenador no encontrado"}


@pytest.mark.parametrize("entrenador_id", ["abc", "0", "-1", "1.5"])
def test_dar_de_baja_rechaza_id_invalido(client, entrenador_id):
    respuesta = client.delete(f"/entrenadores/{entrenador_id}")

    assert respuesta.status_code == 422
    assert respuesta.json()["detail"][0]["loc"] == ["path", "id"]   

def _crear_entrenador(db, nombre):
    entrenador = Entrenador(
        nombre=nombre, apellidos="Prueba", email=f"{uuid4().hex}@example.com"
    )
    db.add(entrenador)
    db.flush()
    return entrenador


def _crear_clase(db, entrenador, dia_semana, hora):
    clase = Clase(
        nombre="Pilates",
        entrenador_id=entrenador.id,
        dia_semana=dia_semana,
        hora=hora,
        duracion_minutos=60,
        aforo_maximo=12,
    )
    db.add(clase)
    db.flush()
    return clase


@pytest.fixture
def entrenador_con_clases(db):
    db.execute(update(Entrenador).values(activo=False))
    original = _crear_entrenador(db, "Ana")
    clases = [
        _crear_clase(db, original, 1, time(10)),
        _crear_clase(db, original, 2, time(18)),
    ]
    return original, clases


def test_baja_traspasa_las_clases_al_sustituto(client, db, entrenador_con_clases):
    original, clases = entrenador_con_clases
    sustituto = _crear_entrenador(db, "Bruno")

    respuesta = client.delete(f"/entrenadores/{original.id}")

    assert respuesta.status_code == 204
    db.refresh(original)
    assert original.activo is False
    for clase in clases:
        db.refresh(clase)
        assert clase.entrenador_id == sustituto.id
        assert clase.activa is True


def test_baja_conserva_las_reservas_de_la_clase(client, db, entrenador_con_clases):
    original, clases = entrenador_con_clases
    sustituto = _crear_entrenador(db, "Bruno")
    socio = Socio(nombre="Clara", apellidos="Prueba", email=f"{uuid4().hex}@example.com")
    db.add(socio)
    db.flush()
    hoy = date.today()
    fecha = hoy + timedelta(days=(clases[0].dia_semana - hoy.isoweekday()) % 7 + 7)
    reserva = Inscripcion(socio_id=socio.id, clase_id=clases[0].id, fecha_clase=fecha)
    db.add(reserva)
    db.flush()

    respuesta = client.delete(f"/entrenadores/{original.id}")

    assert respuesta.status_code == 204
    db.refresh(reserva)
    assert reserva.clase_id == clases[0].id
    assert reserva.fecha_clase == fecha
    db.refresh(clases[0])
    assert clases[0].entrenador_id == sustituto.id


def test_baja_con_cobertura_parcial(client, db, entrenador_con_clases):
    original, (clase_lunes, clase_martes) = entrenador_con_clases
    sustituto = _crear_entrenador(db, "Bruno")
    _crear_clase(db, sustituto, 1, time(10))

    respuesta = client.delete(f"/entrenadores/{original.id}")

    assert respuesta.status_code == 204
    db.refresh(clase_lunes)
    db.refresh(clase_martes)
    assert clase_lunes.entrenador_id == original.id
    assert clase_lunes.activa is False
    assert clase_martes.entrenador_id == sustituto.id
    assert clase_martes.activa is True


def test_baja_sin_sustituto_cancela_las_clases(client, db, entrenador_con_clases):
    original, clases = entrenador_con_clases

    respuesta = client.delete(f"/entrenadores/{original.id}")

    assert respuesta.status_code == 204
    db.refresh(original)
    assert original.activo is False
    for clase in clases:
        db.refresh(clase)
        assert clase.entrenador_id == original.id
        assert clase.activa is False


def test_baja_sin_sustituto_retira_solo_las_reservas_futuras(client, db, entrenador_con_clases):
    original, (clase, _) = entrenador_con_clases
    socio = Socio(nombre="Clara", apellidos="Prueba", email=f"{uuid4().hex}@example.com")
    db.add(socio)
    db.flush()
    hoy = date.today()
    futura = hoy + timedelta(days=(clase.dia_semana - hoy.isoweekday()) % 7 + 7)
    pasada = futura - timedelta(days=28)
    db.add_all(
        [
            Inscripcion(socio_id=socio.id, clase_id=clase.id, fecha_clase=fecha)
            for fecha in (pasada, futura)
        ]
    )
    db.flush()

    respuesta = client.delete(f"/entrenadores/{original.id}")

    assert respuesta.status_code == 204
    fechas = set(db.scalars(select(Inscripcion.fecha_clase).where(Inscripcion.clase_id == clase.id)))
    assert fechas == {pasada}


def test_repetir_la_baja_no_vuelve_a_procesar_las_clases(client, db, entrenador_con_clases):
    original, clases = entrenador_con_clases
    sustituto = _crear_entrenador(db, "Bruno")
    client.delete(f"/entrenadores/{original.id}")
    for clase in clases:
        db.refresh(clase)
        assert clase.entrenador_id == sustituto.id
    nuevo = _crear_clase(db, original, 3, time(12))

    respuesta = client.delete(f"/entrenadores/{original.id}")

    assert respuesta.status_code == 204
    db.refresh(nuevo)
    assert nuevo.entrenador_id == original.id
    assert nuevo.activa is True
