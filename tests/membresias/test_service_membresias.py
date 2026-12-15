from datetime import date
from decimal import Decimal
from unittest.mock import Mock

import pytest
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.membresias import service
from app.membresias.schemas import MembresiaCreate


def datos():
    return MembresiaCreate(
        socio_id=2,
        fecha_inicio=date(2026, 12, 1),
        fecha_fin=date(2026, 12, 31),
        precio=Decimal("30.00"),
    )


def test_crear_membresia():
    db = Mock(spec=Session)
    db.get.return_value = Mock()
    membresia = service.crear_membresia(db, datos())
    assert membresia.socio_id == 2
    assert membresia.precio == Decimal("30.00")
    db.add.assert_called_once_with(membresia)
    db.commit.assert_called_once()
    db.refresh.assert_called_once_with(membresia)


def test_rechazar_socio_inexistente():
    db = Mock(spec=Session)
    db.get.return_value = None
    with pytest.raises(service.NoEncontradoError):
        service.crear_membresia(db, datos())
    db.add.assert_not_called()
    db.commit.assert_not_called()


def test_error_al_guardar_hace_rollback():
    db = Mock(spec=Session)
    db.get.return_value = Mock()
    db.commit.side_effect = SQLAlchemyError("error de prueba")
    with pytest.raises(SQLAlchemyError):
        service.crear_membresia(db, datos())
    db.rollback.assert_called_once()
    db.refresh.assert_not_called()