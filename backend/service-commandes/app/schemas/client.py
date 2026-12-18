from typing import Optional
from pydantic import BaseModel, ConfigDict, EmailStr


class ClientBase(BaseModel):
    nom: str
    region: Optional[str] = None
    adresse: Optional[str] = None
    segment: Optional[str] = None
    telephone: Optional[str] = None
    email: Optional[str] = None
    id_commercial: Optional[int] = None


class ClientCreation(ClientBase):
    pass


class ClientModification(BaseModel):
    nom: Optional[str] = None
    region: Optional[str] = None
    adresse: Optional[str] = None
    segment: Optional[str] = None
    telephone: Optional[str] = None
    email: Optional[str] = None
    id_commercial: Optional[int] = None


class ClientReponse(ClientBase):
    id_client: int

    model_config = ConfigDict(from_attributes=True)
