from pydantic_settings import BaseSettings, SettingsConfigDict


class Parametres(BaseSettings):
    APP_NAME: str = "Service Commandes - SmartSupply AI"
    DATABASE_URL: str = "postgresql://postgres:postgres@localhost:5432/smartsupply_commandes"
    DEBUG: bool = True

    # Intégration avec service-stocks (réservation / libération / sortie)
    STOCKS_ACTIVE: bool = False
    STOCKS_URL: str = "http://localhost:8002"
    STOCKS_ID_ENTREPOT: int = 1
    STOCKS_TIMEOUT_SECONDES: float = 5.0

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


parametres = Parametres()
