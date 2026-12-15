from unittest.mock import Mock

import pytest
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.entrenadores import service


def test_dar_de_baja_entrenador():
    db = Mock(spec=Session)
    entrenador = Mock(activo=True)
    db.get.return_value = entrenador
    resultado = service.dar_de_baja_entrenador(db, 1)
    assert resultado is entrenador
    assert entrenador.activo is False
    db.commit.assert_called_once()
    db.refresh.assert_called_once_with(entrenador)


def test_dar_de_baja_entrenador_inexistente():
    db = Mock(spec=Session)
    db.get.return_value = None
    assert service.dar_de_baja_entrenador(db, 999999) is None
    db.commit.assert_not_called()


def test_dar_de_baja_entrenador_ya_inactivo():
    db = Mock(spec=Session)
    entrenador = Mock(activo=False)
    db.get.return_value = entrenador
    resultado = service.dar_de_baja_entrenador(db, 1)
    assert resultado is entrenador
    db.commit.assert_not_called()


def test_dar_de_baja_entrenador_con_error_hace_rollback():
    db = Mock(spec=Session)
    db.get.return_value = Mock(activo=True)
    db.commit.side_effect = SQLAlchemyError("fallo")
    with pytest.raises(SQLAlchemyError):
        service.dar_de_baja_entrenador(db, 1)
    db.rollback.assert_called_once()