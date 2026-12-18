"""Configuration du service (lue depuis les variables d'environnement / .env)."""

import os

from dotenv import load_dotenv

load_dotenv()


def _booleen(valeur: str) -> bool:
    return valeur.strip().lower() in ("1", "true", "yes", "oui")


class Settings:
    APP_NAME: str = os.getenv("APP_NAME", "Service Approvisionnements - SmartSupply AI")
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./appro.db")
    DB_SCHEMA: str | None = os.getenv("DB_SCHEMA") or None

    # Intégration service-stocks (entrée en stock à la réception).
    STOCKS_ACTIVE: bool = _booleen(os.getenv("STOCKS_ACTIVE", "true"))
    STOCKS_URL: str = os.getenv("STOCKS_URL", "http://localhost:8002")
    STOCKS_ENTREE_PATH: str = os.getenv("STOCKS_ENTREE_PATH", "/api/stock/in")
    STOCKS_TIMEOUT_SECONDES: float = float(os.getenv("STOCKS_TIMEOUT_SECONDES", "5"))


settings = Settings()
