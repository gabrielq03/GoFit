import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.main import app


@pytest.fixture
def postgres_engine():
    url = os.getenv("TEST_DATABASE_URL")
    if not url:
        if os.getenv("CI", "").lower() == "true":
            pytest.fail("TEST_DATABASE_URL es obligatorio en CI")
        pytest.skip("Configura TEST_DATABASE_URL con una base PostgreSQL local de pruebas")

    parsed = make_url(url)
    if (
        parsed.get_backend_name() != "postgresql"
        or parsed.host not in {"localhost", "127.0.0.1", "::1"}
        or parsed.database != "gofit_test"
    ):
        pytest.fail("Solo se permite PostgreSQL local y la base gofit_test")

    engine = create_engine(url)
    try:
        yield engine
    finally:
        engine.dispose()


@pytest.fixture
def db(postgres_engine):
    with postgres_engine.connect() as connection:
        transaction = connection.begin()
        try:
            with Session(bind=connection, join_transaction_mode="create_savepoint") as session:
                yield session
        finally:
            transaction.rollback()


@pytest.fixture
def client(db, monkeypatch):
    def override_get_db():
        yield db

    monkeypatch.setitem(app.dependency_overrides, get_db, override_get_db)
    with TestClient(app) as test_client:
        yield test_client
