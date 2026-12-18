"""Validation JSON Input/Output (Pydantic)."""

from datetime import datetime, timezone
from typing import Optional

from pydantic import BaseModel, Field, field_validator, model_validator


def _naif(dt: Optional[datetime]) -> Optional[datetime]:
    """Ramène une date aware en UTC naïve pour pouvoir comparer les dates."""
    if dt is not None and dt.tzinfo is not None:
        return dt.astimezone(timezone.utc).replace(tzinfo=None)
    return dt


# ----------------------------- Entrée -----------------------------
class DepotIn(BaseModel):
    id_entrepot: int
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)


class CommandeIn(BaseModel):
    id_commande: int
    poids_total: float = Field(gt=0)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    debut_fenetre: Optional[datetime] = None
    fin_fenetre: Optional[datetime] = None
    urgente: bool = False

    @field_validator("debut_fenetre", "fin_fenetre")
    @classmethod
    def _dates_naives(cls, v):
        return _naif(v)

    @model_validator(mode="after")
    def _fenetre_coherente(self):
        if self.debut_fenetre and self.fin_fenetre and self.fin_fenetre < self.debut_fenetre:
            raise ValueError("fin_fenetre doit être postérieure à debut_fenetre")
        return self


class VehiculeIn(BaseModel):
    id_vehicule: int
    capacite: float = Field(gt=0, description="Capacité en poids (kg)")
    cout_km: float = Field(ge=0, description="Coût par km (MAD)")
    disponible: bool = True


class OptimisationRequest(BaseModel):
    depot: DepotIn
    commandes: list[CommandeIn] = Field(min_length=1)
    vehicules: list[VehiculeIn] = Field(min_length=1)
    heure_depart: Optional[datetime] = None
    vitesse_moyenne_kmh: float = Field(default=40.0, gt=0, le=130)

    @field_validator("heure_depart")
    @classmethod
    def _depart_naif(cls, v):
        return _naif(v)
