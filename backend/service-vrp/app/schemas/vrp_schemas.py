"""Validation JSON Input/Output (Pydantic).

Contrat de l'API VRP :
- Entrée  : OptimisationRequest (POST /api/vrp/optimiser)
- Sortie  : SimulationDetail, IndicateursOut, CarteOut, TourneeOut, ...

Les schémas de sortie utilisent `from_attributes=True` pour pouvoir être
construits directement depuis les modèles SQLAlchemy (SimulationVRP, Tournee,
EtapeTournee, Indicateurs).
"""

from datetime import date, datetime, time
from enum import Enum
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field


class TypeTournee(str, Enum):
    NAIVE = "NAIVE"
    OPTIMISEE = "OPTIMISEE"


class StatutSimulation(str, Enum):
    EN_COURS = "EN_COURS"
    TERMINEE = "TERMINEE"
    ECHEC = "ECHEC"


class _OrmModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# --------------------------------------------------------------------------
# Entrée
# --------------------------------------------------------------------------
class OptimisationRequest(BaseModel):
    """Corps de POST /api/vrp/optimiser."""

    nom: Optional[str] = Field(None, max_length=150, description="Nom libre de la simulation")
    date_livraison: Optional[date] = Field(
        None, description="Ne sélectionne que les commandes à livrer ce jour-là"
    )
    id_depot: Optional[int] = Field(None, description="Dépôt de départ (défaut : dépôt principal)")
    commande_ids: Optional[List[int]] = Field(
        None, description="Commandes à inclure (défaut : toutes les commandes à livrer)"
    )
    vehicule_ids: Optional[List[int]] = Field(
        None, description="Véhicules à utiliser (défaut : tous les véhicules disponibles)"
    )
    utiliser_osrm: bool = Field(True, description="False = distances Haversine uniquement")
    temps_limite_s: int = Field(10, ge=1, le=300, description="Temps max alloué à OR-Tools (s)")


# --------------------------------------------------------------------------
# Briques communes
# --------------------------------------------------------------------------
class PointGPS(BaseModel):
    lat: float = Field(..., ge=-90, le=90)
    lng: float = Field(..., ge=-180, le=180)


class VehiculeOut(_OrmModel):
    id: int
    immatriculation: Optional[str] = None
    capacite_kg: float
    cout_km: float


# --------------------------------------------------------------------------
# Tournées et étapes
# --------------------------------------------------------------------------
class EtapeOut(_OrmModel):
    id: int
    ordre: int = Field(..., description="Position dans la tournée (1 = première livraison)")
    id_commande: Optional[int] = None
    client: Optional[str] = None
    adresse: Optional[str] = None
    lat: float
    lng: float
    distance_depuis_precedent_km: float = 0.0
    duree_depuis_precedent_min: float = 0.0
    heure_arrivee: Optional[time] = None
    charge_cumulee_kg: float = 0.0


class TourneeOut(_OrmModel):
    id: int
    type_tournee: TypeTournee
    vehicule: Optional[VehiculeOut] = None
    distance_totale_km: float
    duree_totale_min: float
    cout_total: float
    charge_totale_kg: float
    etapes: List[EtapeOut] = []


class FeuilleDeRoute(TourneeOut):
    """Feuille de route d'un camion : tournée + dépôt de départ/retour."""

    depot: Optional[PointGPS] = None


# --------------------------------------------------------------------------
# Indicateurs
# --------------------------------------------------------------------------
class IndicateursOut(_OrmModel):
    km_naive: float
    km_optimisee: float
    gain_km: float
    gain_km_pct: float = Field(..., description="(km_naive - km_optimisee) / km_naive * 100")
    cout_naive: float
    cout_optimisee: float
    gain_cout: float
    gain_cout_pct: float
    nb_vehicules_naive: int
    nb_vehicules_optimisee: int


# --------------------------------------------------------------------------
# Simulations
# --------------------------------------------------------------------------
class SimulationResume(_OrmModel):
    """Ligne de l'historique (GET /api/vrp/simulations)."""

    id: int
    nom: Optional[str] = None
    date_creation: datetime
    statut: StatutSimulation
    nb_commandes: int
    gain_km_pct: Optional[float] = None
    gain_cout_pct: Optional[float] = None


class SimulationDetail(_OrmModel):
    """Détail naïve vs optimisée (GET /api/vrp/simulations/{id})."""

    id: int
    nom: Optional[str] = None
    date_creation: datetime
    statut: StatutSimulation
    nb_commandes: int
    naive: List[TourneeOut] = []
    optimisee: List[TourneeOut] = []
    indicateurs: Optional[IndicateursOut] = None


# --------------------------------------------------------------------------
# Carte (Leaflet)
# --------------------------------------------------------------------------
class PointCarte(PointGPS):
    ordre: int = Field(..., description="0 = dépôt, 1..n = étapes")
    libelle: Optional[str] = None


class TraceTournee(BaseModel):
    id_tournee: int
    vehicule: Optional[str] = None
    couleur: str = Field("#3388ff", description="Couleur du tracé (hex)")
    points: List[PointCarte] = Field(..., description="Marqueurs dans l'ordre de passage")
    trace: List[List[float]] = Field(
        ..., description="Polyligne [[lat, lng], ...] directement utilisable par L.polyline"
    )


class CarteOut(BaseModel):
    id_simulation: int
    depot: PointGPS
    naive: List[TraceTournee] = []
    optimisee: List[TraceTournee] = []


# --------------------------------------------------------------------------
# Divers
# --------------------------------------------------------------------------
class OptimisationResponse(BaseModel):
    id_simulation: int
    statut: StatutSimulation
    indicateurs: Optional[IndicateursOut] = None


class MessageOut(BaseModel):
    message: str


class SeedOut(BaseModel):
    message: str
    nb_commandes: int
    nb_vehicules: int
