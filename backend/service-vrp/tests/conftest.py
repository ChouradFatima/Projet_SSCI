import os

# Base SQLite en mémoire, sans OSRM, pour des tests reproductibles (avant tout import de l'application).
os.environ["DATABASE_URL"] = "sqlite://"
os.environ["DB_SCHEMA"] = ""
os.environ["OSRM_URL"] = ""

import pytest

from app.db.database import Base, SessionLocal, engine, init_db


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
