import os

# Base SQLite en mémoire, sans OSRM, solveur rapide, pour des tests reproductibles
# (avant tout import de l'application).
os.environ["DATABASE_URL"] = "sqlite://"
os.environ["DB_SCHEMA"] = ""
os.environ["OSRM_URL"] = ""
os.environ["SOLVER_TIME_LIMIT_S"] = "1"

import pytest
from fastapi.testclient import TestClient

from app.db.database import Base, SessionLocal, engine, init_db
from app.main import app


@pytest.fixture()
def db():
    """Session sur une base vierge (les 6 tables du MLD sont créées)."""
    init_db()
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def client():
    """Client HTTP de l'API sur une base vierge (le lifespan crée les tables)."""
    with TestClient(app) as c:
        yield c
    Base.metadata.drop_all(bind=engine)
