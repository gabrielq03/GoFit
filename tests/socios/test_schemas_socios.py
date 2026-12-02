import pytest
from pydantic import ValidationError
from app.socios.schemas import SocioCreate

VALIDO = {"nombre": "Ana", "apellidos": "García", "email": "ana@example.com"}


def test_datos_validos():
    assert SocioCreate(**VALIDO).telefono is None


@pytest.mark.parametrize("campo", ["nombre", "apellidos", "email"])
def test_campo_obligatorio(campo):
    datos = {k: v for k, v in VALIDO.items() if k != campo}
    with pytest.raises(ValidationError):
        SocioCreate(**datos)


@pytest.mark.parametrize("cambio", [
    {"nombre": "   "}, {"apellidos": ""}, {"email": "incorrecto"},
    {"nombre": "a" * 101}, {"telefono": "1" * 21}, {"activo": False},
    {"email": "a" * 60 + "@" + "b" * 60 + "." + "c" * 40 + ".com"},
])
def test_datos_invalidos(cambio):
    with pytest.raises(ValidationError):
        SocioCreate(**(VALIDO | cambio))
