"""Lecture du fichier .env (DATABASE_URL, OSRM_URL, ...)."""

import os

from dotenv import load_dotenv

load_dotenv()


class Settings:
    # SQLite par défaut pour lancer le service seul ; PostgreSQL en production.
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./vrp.db")
    # Schéma PostgreSQL (ex. "vrp"). Vide = pas de schéma (SQLite, tests).
    DB_SCHEMA: str | None = os.getenv("DB_SCHEMA") or None
    # URL d'OSRM. Vide ou injoignable => repli sur Haversine.
    OSRM_URL: str = os.getenv("OSRM_URL", "")
    OSRM_TIMEOUT_S: float = float(os.getenv("OSRM_TIMEOUT_S", "5"))


settings = Settings()
