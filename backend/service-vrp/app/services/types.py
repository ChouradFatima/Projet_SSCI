"""Structures de données internes partagées par les services de calcul.

Convention : le noeud 0 est le dépôt ; la commande d'indice i (0-based) est le noeud i + 1.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class Route:
    id_vehicule: int
    capacite: float
    cout_km: float
    noeuds: list[int] = field(default_factory=list)  # indices de noeuds (>= 1), dépôt exclu


@dataclass
class EtapeCalculee:
    ordre_passage: int
    id_commande: int
    heure_arrivee: datetime
    respecte_fenetre: Optional[bool]


@dataclass
class TourneeCalculee:
    type_tournee: str
    id_vehicule: int
    capacite: float
    heure_depart: datetime
    charge_totale: float
    distance_totale: float
    duree_totale_min: int
    cout_total: float
    etapes: list[EtapeCalculee]
