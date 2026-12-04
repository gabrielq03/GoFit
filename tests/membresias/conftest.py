import os
from datetime import date, datetime
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.main import app
from app.membresias import service
from app.membresias.models import Membresia
from app.socios.models import Socio


@pytest.fixture
def db():
    url = os.getenv("TEST_DATABASE_URL")
    if not url:
        if os.getenv("CI", "").lower() == "true":
            pytest.fail("TEST_DATABASE_URL es obligatorio en CI")
        pytest.skip("Configura PostgreSQL local gofit_test en TEST_DATABASE_URL")
    parsed = make_url(url)
    if (parsed.get_backend_name() != "postgresql"
            or parsed.host not in {"localhost", "127.0.0.1", "::1"}
            or parsed.database != "gofit_test"):
        pytest.fail("Solo se permite PostgreSQL local y la base gofit_test")
    engine = create_engine(url)
    try:
        with engine.connect() as connection:
            transaction = connection.begin()
            with Session(bind=connection, join_transaction_mode="create_savepoint") as session:
                yield session
            transaction.rollback()
    finally:
        engine.dispose()


@pytest.fixture
def client(db):
    def override_db():
        yield db
    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[service.fecha_actual] = lambda: date(2026, 12, 10)
    app.dependency_overrides[service.momento_actual] = lambda: datetime(2026, 12, 10, 12)
    try:
        with TestClient(app) as client:
            yield client
    finally:
        app.dependency_overrides.pop(get_db, None)
        app.dependency_overrides.pop(service.fecha_actual, None)
        app.dependency_overrides.pop(service.momento_actual, None)


@pytest.fixture
def socio(db):
    socio = Socio(nombre="Ana", apellidos="Prueba", email="ana.us04@example.com")
    db.add(socio)
    db.commit()
    return socio


@pytest.fixture
def membresia(db, socio):
    membresia = Membresia(socio_id=socio.id, fecha_inicio=date(2026, 12, 1),
                          fecha_fin=date(2026, 12, 31), precio=Decimal("30.00"))
    db.add(membresia)
    db.commit()
    return membresia
