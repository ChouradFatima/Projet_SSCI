from pydantic_settings import BaseSettings, SettingsConfigDict


class Parametres(BaseSettings):
    APP_NAME: str = "Service Commandes - SmartSupply AI"
    DATABASE_URL: str = "postgresql://postgres:postgres@localhost:5432/smartsupply_commandes"
    DEBUG: bool = True

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


parametres = Parametres()
