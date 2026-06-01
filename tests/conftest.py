import pytest
import os
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker
from fastapi.testclient import TestClient
import sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../services/api"))

from database import Base, get_db
from main import app

# Set TEST_DATABASE_URL env var to override. Default assumes docker-compose db service on localhost.
TEST_DB_URL = os.environ.get(
    "TEST_DATABASE_URL",
    "postgresql://priceintel:priceintel@localhost:5432/priceintel_test"
)

@pytest.fixture(scope="session")
def db_engine():
    engine = create_engine(TEST_DB_URL, pool_pre_ping=True)
    with engine.connect() as conn:
        conn.execute(text('CREATE EXTENSION IF NOT EXISTS "pgcrypto"'))
        conn.commit()
    Base.metadata.create_all(engine)
    yield engine
    Base.metadata.drop_all(engine)
    engine.dispose()

@pytest.fixture
def db(db_engine):
    connection = db_engine.connect()
    transaction = connection.begin()
    TestingSession = sessionmaker(bind=connection)
    session = TestingSession()
    session.begin_nested()  # savepoint — inner commits stay local

    yield session

    session.close()
    transaction.rollback()
    connection.close()

@pytest.fixture
def client(db):
    def override_get_db():
        yield db
    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
