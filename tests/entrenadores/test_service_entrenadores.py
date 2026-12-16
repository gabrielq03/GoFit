from unittest.mock import Mock, call

import pytest
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.clases.service import ConflictoClaseError
from app.entrenadores import service


def test_dar_de_baja_entrenador(monkeypatch):
    db = Mock(spec=Session)
    entrenador = Mock(activo=True)
    db.get.return_value = entrenador
    cubrir = Mock()
    monkeypatch.setattr(service, "_cubrir_clases", cubrir)

    resultado = service.dar_de_baja_entrenador(db, 1)

    assert resultado is entrenador
    assert entrenador.activo is False
    db.flush.assert_called_once()
    cubrir.assert_called_once_with(db, 1)
    db.commit.assert_called_once()
    db.refresh.assert_called_once_with(entrenador)


def test_dar_de_baja_entrenador_inexistente(monkeypatch):
    db = Mock(spec=Session)
    db.get.return_value = None
    cubrir = Mock()
    monkeypatch.setattr(service, "_cubrir_clases", cubrir)

    assert service.dar_de_baja_entrenador(db, 999999) is None
    cubrir.assert_not_called()
    db.commit.assert_not_called()


def test_dar_de_baja_entrenador_ya_inactivo(monkeypatch):
    db = Mock(spec=Session)
    entrenador = Mock(activo=False)
    db.get.return_value = entrenador
    cubrir = Mock()
    monkeypatch.setattr(service, "_cubrir_clases", cubrir)

    resultado = service.dar_de_baja_entrenador(db, 1)

    assert resultado is entrenador
    cubrir.assert_not_called()
    db.commit.assert_not_called()


def test_dar_de_baja_entrenador_con_error_al_confirmar_hace_rollback(monkeypatch):
    db = Mock(spec=Session)
    db.get.return_value = Mock(activo=True)
    db.commit.side_effect = SQLAlchemyError("fallo")
    monkeypatch.setattr(service, "_cubrir_clases", Mock())

    with pytest.raises(SQLAlchemyError):
        service.dar_de_baja_entrenador(db, 1)

    db.rollback.assert_called_once()


def test_dar_de_baja_entrenador_con_error_al_reasignar_no_confirma(monkeypatch):
    db = Mock(spec=Session)
    db.get.return_value = Mock(activo=True)
    monkeypatch.setattr(service, "_cubrir_clases", Mock(side_effect=SQLAlchemyError("fallo")))

    with pytest.raises(SQLAlchemyError):
        service.dar_de_baja_entrenador(db, 1)

    db.commit.assert_not_called()
    db.rollback.assert_called_once()


def test_cubrir_clases_prueba_candidatos_hasta_encontrar_sustituto(monkeypatch):

    db = Mock(spec=Session)

    clase_10 = Mock(id=10)
    clase_11 = Mock(id=11)

    db.scalars.return_value = [clase_10, clase_11]

    candidatos = Mock(
        side_effect=[
            [2, 3],
            [3, 2],
        ]
    )

    monkeypatch.setattr(
        service,
        "_candidatos_disponibles",
        candidatos,
    )

    def reasignar(db_, clase_id, candidato_id):

        if (clase_id, candidato_id) == (10, 2):
            raise ConflictoClaseError("ocupado")

    reasignar_mock = Mock(side_effect=reasignar)

    monkeypatch.setattr(
        service,
        "reasignar_entrenador",
        reasignar_mock,
    )

    service._cubrir_clases(db, 1)

    assert reasignar_mock.call_args_list == [
        call(db, 10, 2),
        call(db, 10, 3),
        call(db, 11, 3),
    ]


@pytest.mark.parametrize("candidatos", [[], [2, 3]])
def test_cubrir_clases_cancela_si_no_hay_sustituto(
    monkeypatch,
    candidatos,
):

    db = Mock(spec=Session)

    clase = Mock(
        id=10,
        entrenador_id=1,
        activa=True,
    )

    db.scalars.return_value = [clase]
    db.get.return_value = clase

    reasignar = Mock(
        side_effect=ConflictoClaseError("ocupado")
    )

    cancelar = Mock()

    monkeypatch.setattr(
        service,
        "_candidatos_disponibles",
        Mock(return_value=candidatos),
    )

    monkeypatch.setattr(
        service,
        "reasignar_entrenador",
        reasignar,
    )

    monkeypatch.setattr(
        service,
        "cancelar_clase",
        cancelar,
    )

    service._cubrir_clases(db, 1)

    assert reasignar.call_args_list == [
        call(db, 10, id_) for id_ in candidatos
    ]

    cancelar.assert_called_once_with(db, 10)

    db.commit.assert_not_called()


def test_no_cancela_una_clase_ya_reasignada(monkeypatch):

    db = Mock(spec=Session)

    db.scalars.return_value = [
        Mock(id=10, entrenador_id=1)
    ]

    db.get.return_value = Mock(
        id=10,
        entrenador_id=4,
        activa=True,
    )

    cancelar = Mock()

    monkeypatch.setattr(
        service,
        "_candidatos_disponibles",
        Mock(return_value=[]),
    )

    monkeypatch.setattr(
        service,
        "cancelar_clase",
        cancelar,
    )

    service._cubrir_clases(db, 1)

    cancelar.assert_not_called()


def test_cubrir_clases_sin_clases_no_reasigna(monkeypatch):

    db = Mock(spec=Session)

    db.scalars.return_value = []

    reasignar_mock = Mock()

    monkeypatch.setattr(
        service,
        "reasignar_entrenador",
        reasignar_mock,
    )

    service._cubrir_clases(db, 1)

    reasignar_mock.assert_not_called()