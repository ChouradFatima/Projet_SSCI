import os

# Base SQLite en mémoire et solveur rapide pour les tests (avant l'import de l'application).
os.environ["DATABASE_URL"] = "sqlite://"
os.environ["DB_SCHEMA"] = ""
os.environ["OSRM_URL"] = ""
os.environ["SOLVER_TIME_LIMIT_S"] = "1"

import pytest
from fastapi.testclient import TestClient

from app.db.database import Base, engine
from app.main import app


@pytest.fixture()
def client():
    with TestClient(app) as c:  # le lifespan crée les tables
        yield c
    Base.metadata.drop_all(bind=engine)
