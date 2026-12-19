"""Lecture du fichier .env (DATABASE_URL, OSRM_URL, ...)."""

import os

from dotenv import load_dotenv

load_dotenv()


class Settings:
    APP_NAME: str = "Service VRP - SmartSupply AI"
    # SQLite par défaut pour lancer le service seul ; PostgreSQL en production.
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./vrp.db")
    # Schéma PostgreSQL (ex. "vrp"). Vide = pas de schéma (SQLite, tests).
    DB_SCHEMA: str | None = os.getenv("DB_SCHEMA") or None
    # URL d'OSRM. Vide ou injoignable => repli sur Haversine.
    OSRM_URL: str = os.getenv("OSRM_URL", "")
    OSRM_TIMEOUT_S: float = float(os.getenv("OSRM_TIMEOUT_S", "5"))
    # Temps maximum de recherche d'OR-Tools (secondes).
    SOLVER_TIME_LIMIT_S: float = float(os.getenv("SOLVER_TIME_LIMIT_S", "5"))
    # Temps de service par arrêt (minutes).
    SERVICE_MIN: int = int(os.getenv("SERVICE_MIN", "10"))
    # Environnement : "production" désactive les routes de développement (POST /seed).
    APP_ENV: str = os.getenv("APP_ENV", "dev")
    # Origines CORS autorisées, séparées par des virgules. "*" = toutes (défaut, dev).
    CORS_ORIGINS: list[str] = [o.strip() for o in os.getenv("CORS_ORIGINS", "*").split(",") if o.strip()]


settings = Settings()
