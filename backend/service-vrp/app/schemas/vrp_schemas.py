"""Validation JSON Input/Output (Pydantic)."""

from datetime import datetime, timezone
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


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


# ----------------------------- Sortie -----------------------------
class EtapeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_etape_tournee: int
    ordre_passage: int
    id_commande: int
    heure_arrivee: Optional[datetime]
    respecte_fenetre: Optional[bool]


class TourneeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_tournee: int
    type_tournee: str
    id_vehicule: int
    heure_depart: Optional[datetime]
    charge_totale: Optional[float]
    distance_totale: Optional[float]
    duree_totale_min: Optional[int]
    cout_total: Optional[float]
    etapes: list[EtapeOut]


class IndicateursOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    type_tournee: str
    distance_totale: Optional[float]
    cout_total: Optional[float]
    nb_vehicules: Optional[int]
    respect_capacites: Optional[bool]
    taux_respect_fenetres: Optional[float]


class ResultatOut(BaseModel):
    indicateurs: Optional[IndicateursOut] = None
    tournees: list[TourneeOut] = []


class GainOut(BaseModel):
    gain_distance_km: float
    gain_distance_pct: float
    gain_cout: float
    gain_cout_pct: float
    vehicules_economises: int


class NonAffecteeOut(BaseModel):
    id_commande: int
    raison: str


class SimulationOut(BaseModel):
    id_simulation_vrp: int
    date_simulation: datetime
    statut: str
    id_entrepot: int
    source_matrice: Optional[str] = None
    initiale: ResultatOut
    optimisee: ResultatOut
    gain: Optional[GainOut] = None
    non_affectees: list[NonAffecteeOut] = []


class IndicateursComparaisonOut(BaseModel):
    """Réponse de GET /simulations/{id}/indicateurs : les deux tournées et le gain."""

    initiale: Optional[IndicateursOut] = None
    optimisee: Optional[IndicateursOut] = None
    gain: Optional[GainOut] = None


# ----------------------------- Carte (Leaflet) -----------------------------
class DepotCarteOut(BaseModel):
    type: str
    id: int  # id de l'entrepôt
    latitude: float
    longitude: float


class PointCarteOut(BaseModel):
    ordre: int
    id_commande: int
    latitude: float
    longitude: float


class TourneeCarteOut(BaseModel):
    id_tournee: int
    type_tournee: str
    id_vehicule: int
    points: list[PointCarteOut]
    trace: list[list[float]]  # [[lat, lng], ...] dépôt -> arrêts -> dépôt, prêt pour L.polyline


class CarteOut(BaseModel):
    depot: DepotCarteOut
    tournees: list[TourneeCarteOut]


class SimulationResumeOut(BaseModel):
    id_simulation_vrp: int
    date_simulation: datetime
    statut: str
    id_entrepot: int
    nb_commandes: int
    gain_distance_pct: Optional[float] = None
    gain_cout_pct: Optional[float] = None
