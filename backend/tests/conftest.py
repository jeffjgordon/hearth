import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base, get_db
from app.main import app
from app.models.calendar import Calendar
from app.services.calendars import FAMILY_COLOR


@pytest.fixture
def db():
    """A fresh in-memory database for every test."""
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)

    @event.listens_for(engine, "connect")
    def _enforce_foreign_keys(dbapi_connection, _):
        dbapi_connection.execute("PRAGMA foreign_keys=ON")

    Base.metadata.create_all(engine)
    session = sessionmaker(bind=engine, autoflush=False)()
    yield session
    session.close()
    engine.dispose()


@pytest.fixture
def client(db):
    app.dependency_overrides[get_db] = lambda: db
    # Not used as a context manager, so app startup is skipped (no real database touched)
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture
def make_user(client):
    def _make(name="Sam", role="child", pin=None):
        r = client.post("/users/", json={
            "username": name.lower(), "name": name, "role": role,
            "points_balance": 0, "cash_earned": 0.0, "pin_code": pin,
        })
        assert r.status_code < 300, r.text
        return r.json()
    return _make


@pytest.fixture
def make_chore(client):
    def _make(**overrides):
        body = {"title": "Dishes", "chore_type": "pool", "frequency": "daily", "point_value": 10, **overrides}
        r = client.post("/chores/", json=body)
        assert r.status_code == 201, r.text
        return r.json()
    return _make


@pytest.fixture
def family(db):
    calendar = Calendar(kind="family", name="Whole Family", color=FAMILY_COLOR)
    db.add(calendar)
    db.commit()
    db.refresh(calendar)
    return calendar
