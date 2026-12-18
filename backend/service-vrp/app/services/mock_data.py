"""Données et "solveurs" factices en mémoire pour développer l'API sans attendre.

TEMPORAIRE : à remplacer par la vraie base (models.py) et les vrais solveurs
(naive_solver.py, ortools_solver.py) quand Personne 1 et 2 auront terminé.
Les routes n'appellent que `store`, donc seul ce fichier sera à débrancher.
"""

import math
from datetime import datetime, time, timedelta
from itertools import count
from typing import Dict, List, Optional, Tuple

from app.schemas.vrp_schemas import (
    EtapeOut,
    PointGPS,
    SimulationDetail,
    StatutSimulation,
    TourneeOut,
    TypeTournee,
    VehiculeOut,
)
from app.services.comparison_service import comparer

DEPOT = PointGPS(lat=33.5731, lng=-7.5898)  # Casablanca
VITESSE_KMH = 40.0
SERVICE_MIN = 5  # temps passé chez chaque client
HEURE_DEPART = time(8, 0)

# (id_commande, client, adresse, lat, lng, poids_kg), volontairement en désordre
COMMANDES: List[Tuple[int, str, str, float, float, float]] = [
    (1, "Client A", "Ain Sebaa", 33.6040, -7.5320, 80),
    (2, "Client B", "Maarif", 33.5890, -7.6360, 60),
    (3, "Client C", "Ain Diab", 33.5950, -7.6700, 90),
    (4, "Client D", "Sidi Maarouf", 33.5340, -7.6420, 70),
    (5, "Client E", "Hay Hassani", 33.5650, -7.6850, 85),
    (6, "Client F", "Bernoussi", 33.6050, -7.5100, 75),
    (7, "Client G", "Oulfa", 33.5500, -7.6200, 65),
    (8, "Client H", "Sidi Moumen", 33.5950, -7.4900, 95),
]
VEHICULES = [
    VehiculeOut(id=1, immatriculation="12345-A-1", capacite_kg=300, cout_km=2.5),
    VehiculeOut(id=2, immatriculation="67890-B-2", capacite_kg=300, cout_km=2.5),
    VehiculeOut(id=3, immatriculation="24680-C-3", capacite_kg=300, cout_km=2.5),
]

Commande = Tuple[int, str, str, float, float, float]


def _haversine_km(lat1: float, lng1: float, lat2: float, lng2: float) -> float:
    r = 6371.0
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def _decouper_par_capacite(commandes: List[Commande], capacite: float) -> List[List[Commande]]:
    groupes: List[List[Commande]] = [[]]
    charge = 0.0
    for c in commandes:
        if charge + c[5] > capacite and groupes[-1]:
            groupes.append([])
            charge = 0.0
        groupes[-1].append(c)
        charge += c[5]
    return groupes


def _plus_proche_voisin(commandes: List[Commande]) -> List[Commande]:
    restantes = list(commandes)
    ordre: List[Commande] = []
    lat, lng = DEPOT.lat, DEPOT.lng
    while restantes:
        suivante = min(restantes, key=lambda c: _haversine_km(lat, lng, c[3], c[4]))
        restantes.remove(suivante)
        ordre.append(suivante)
        lat, lng = suivante[3], suivante[4]
    return ordre


def _balayage(commandes: List[Commande]) -> List[Commande]:
    """Trie les commandes par angle autour du dépôt (regroupe les zones)."""
    return sorted(commandes, key=lambda c: math.atan2(c[4] - DEPOT.lng, c[3] - DEPOT.lat))


class MockStore:
    """Stockage en mémoire des simulations."""

    def __init__(self) -> None:
        self.reset()

    # -- gestion de l'état ------------------------------------------------
    def reset(self) -> None:
        self._simulations: Dict[int, SimulationDetail] = {}
        self._sim_ids = count(1)
        self._tournee_ids = count(1)
        self._etape_ids = count(1)
        self.creer_simulation("Simulation de démonstration")

    # -- fabrication d'une tournée ---------------------------------------
    def _tournee(
        self, type_tournee: TypeTournee, vehicule: VehiculeOut, commandes: List[Commande]
    ) -> TourneeOut:
        etapes: List[EtapeOut] = []
        lat, lng = DEPOT.lat, DEPOT.lng
        horloge = datetime.combine(datetime.today(), HEURE_DEPART)
        km_total, duree_total, charge = 0.0, 0.0, 0.0

        for ordre, (id_cmd, client, adresse, clat, clng, poids) in enumerate(commandes, 1):
            km = _haversine_km(lat, lng, clat, clng)
            minutes = km / VITESSE_KMH * 60
            horloge += timedelta(minutes=minutes)
            charge += poids
            etapes.append(
                EtapeOut(
                    id=next(self._etape_ids),
                    ordre=ordre,
                    id_commande=id_cmd,
                    client=client,
                    adresse=adresse,
                    lat=clat,
                    lng=clng,
                    distance_depuis_precedent_km=round(km, 2),
                    duree_depuis_precedent_min=round(minutes, 1),
                    heure_arrivee=horloge.time().replace(microsecond=0),
                    charge_cumulee_kg=charge,
                )
            )
            horloge += timedelta(minutes=SERVICE_MIN)
            km_total += km
            duree_total += minutes + SERVICE_MIN
            lat, lng = clat, clng

        # retour au dépôt
        km_retour = _haversine_km(lat, lng, DEPOT.lat, DEPOT.lng)
        km_total += km_retour
        duree_total += km_retour / VITESSE_KMH * 60

        return TourneeOut(
            id=next(self._tournee_ids),
            type_tournee=type_tournee,
            vehicule=vehicule,
            distance_totale_km=round(km_total, 2),
            duree_totale_min=round(duree_total, 1),
            cout_total=round(km_total * vehicule.cout_km, 2),
            charge_totale_kg=charge,
            etapes=etapes,
        )

    def _tournees(
        self, type_tournee: TypeTournee, groupes: List[List[Commande]]
    ) -> List[TourneeOut]:
        return [
            self._tournee(type_tournee, VEHICULES[i % len(VEHICULES)], g)
            for i, g in enumerate(groupes)
            if g
        ]

    # -- API du store -----------------------------------------------------
    def creer_simulation(
        self, nom: Optional[str] = None, commande_ids: Optional[List[int]] = None
    ) -> SimulationDetail:
        commandes = [c for c in COMMANDES if not commande_ids or c[0] in commande_ids]
        if not commandes:
            raise ValueError("Aucune commande sélectionnée")
        capacite = VEHICULES[0].capacite_kg

        # Naïve : ordre d'arrivée des commandes, camion rempli puis suivant.
        naive = self._tournees(TypeTournee.NAIVE, _decouper_par_capacite(commandes, capacite))
        # Optimisée (factice) : balayage par zone + plus proche voisin.
        groupes = _decouper_par_capacite(_balayage(commandes), capacite)
        optimisee = self._tournees(
            TypeTournee.OPTIMISEE, [_plus_proche_voisin(g) for g in groupes]
        )

        sim_id = next(self._sim_ids)
        detail = comparer(
            id=sim_id,
            nom=nom or f"Simulation {sim_id}",
            date_creation=datetime.now(),
            statut=StatutSimulation.TERMINEE,
            naive=naive,
            optimisee=optimisee,
        )
        self._simulations[sim_id] = detail
        return detail

    def lister(self) -> List[SimulationDetail]:
        return sorted(self._simulations.values(), key=lambda s: s.id, reverse=True)

    def get(self, id_simulation: int) -> Optional[SimulationDetail]:
        return self._simulations.get(id_simulation)

    def supprimer(self, id_simulation: int) -> bool:
        return self._simulations.pop(id_simulation, None) is not None

    def trouver_tournee(self, id_tournee: int) -> Optional[TourneeOut]:
        for sim in self._simulations.values():
            for t in sim.naive + sim.optimisee:
                if t.id == id_tournee:
                    return t
        return None


store = MockStore()
