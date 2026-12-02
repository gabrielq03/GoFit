from types import SimpleNamespace
from unittest.mock import Mock
import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.socios import service
from app.socios.schemas import SocioCreate


def datos():
    return SocioCreate(nombre="Ana", apellidos="García", email="ana@example.com")


def test_crear_socio():
    db = Mock(spec=Session)
    db.scalar.return_value = None
    socio = service.crear_socio(db, datos())
    assert socio.email == "ana@example.com"
    db.add.assert_called_once_with(socio)
    db.commit.assert_called_once()
    db.refresh.assert_called_once_with(socio)


def test_rechazar_email_existente():
    db = Mock(spec=Session)
    db.scalar.return_value = Mock(activo=False)
    with pytest.raises(service.EmailDuplicadoError):
        service.crear_socio(db, datos())
    db.add.assert_not_called()
    db.commit.assert_not_called()


@pytest.mark.parametrize("restriccion", ["socios_email_key", "otra_restriccion"])
def test_error_integridad(restriccion):
    db = Mock(spec=Session)
    db.scalar.return_value = None
    original = Exception("error de prueba")
    original.pgcode = "23505"
    original.diag = SimpleNamespace(constraint_name=restriccion)
    db.commit.side_effect = IntegrityError("INSERT", {}, original)
    esperado = (service.EmailDuplicadoError if restriccion == "socios_email_key" else IntegrityError)
    with pytest.raises(esperado):
        service.crear_socio(db, datos())
    db.rollback.assert_called_once()


def test_dar_de_baja_socio():
    db = Mock(spec=Session)
    socio = Mock(activo=True)
    db.get.return_value = socio
    resultado = service.dar_de_baja_socio(db, 1)
    assert resultado is socio
    assert socio.activo is False
    db.commit.assert_called_once()
    db.refresh.assert_called_once_with(socio)


def test_dar_de_baja_socio_inexistente():
    db = Mock(spec=Session)
    db.get.return_value = None
    assert service.dar_de_baja_socio(db, 999999) is None
    db.commit.assert_not_called()


def test_cancelar_reservas_futuras():
    db = Mock(spec=Session)
    service.cancelar_reservas_futuras(db, 1)
    db.execute.assert_called_once()
    db.commit.assert_not_called()