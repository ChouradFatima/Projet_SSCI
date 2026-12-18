from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

from app.core.config import parametres

connect_args = {}
if parametres.DATABASE_URL.startswith("sqlite"):
    connect_args = {"check_same_thread": False}

moteur = create_engine(parametres.DATABASE_URL, connect_args=connect_args)
SessionLocale = sessionmaker(autocommit=False, autoflush=False, bind=moteur)

Base = declarative_base()


def obtenir_db():
    db = SessionLocale()
    try:
        yield db
    finally:
        db.close()
