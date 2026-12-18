"""Routes de l'API VRP.

Pour l'instant les routes lisent/écrivent dans `mock_data.store` (en mémoire).
Quand la base et les solveurs seront prêts, seul ce branchement change : les
schémas et les URLs de l'API restent identiques.
"""

import os
from typing import List, Optional

from fastapi import APIRouter, HTTPException, status

from app.schemas.vrp_schemas import (
    CarteOut,
    FeuilleDeRoute,
    IndicateursOut,
    MessageOut,
    OptimisationRequest,
    OptimisationResponse,
    SeedOut,
    SimulationDetail,
    SimulationResume,
)
from app.services.comparison_service import construire_carte, resumer
from app.services.mock_data import COMMANDES, DEPOT, VEHICULES, store

router = APIRouter(prefix="/api/vrp", tags=["vrp"])


def _simulation_ou_404(id: int) -> SimulationDetail:
    simulation = store.get(id)
    if simulation is None:
        raise HTTPException(status_code=404, detail=f"Simulation {id} introuvable")
    return simulation


@router.post(
    "/optimiser", response_model=OptimisationResponse, status_code=status.HTTP_201_CREATED
)
def lancer_optimisation(requete: Optional[OptimisationRequest] = None):
    """Lance le calcul (naïve + optimisée) et sauvegarde la simulation."""
    requete = requete or OptimisationRequest()
    try:
        simulation = store.creer_simulation(requete.nom, requete.commande_ids)
    except ValueError as erreur:
        raise HTTPException(status_code=422, detail=str(erreur))
    return OptimisationResponse(
        id_simulation=simulation.id,
        statut=simulation.statut,
        indicateurs=simulation.indicateurs,
    )


@router.get("/simulations", response_model=List[SimulationResume])
def historique_simulations():
    """Historique des simulations (la plus récente d'abord)."""
    return [resumer(s) for s in store.lister()]


@router.get("/simulations/{id}", response_model=SimulationDetail)
def detail_simulation(id: int):
    """Détails de la simulation (Naïve / Optimisée)."""
    return _simulation_ou_404(id)


@router.get("/simulations/{id}/carte", response_model=CarteOut)
def carte_simulation(id: int):
    """Coordonnées et tracés pour Leaflet."""
    return construire_carte(_simulation_ou_404(id), DEPOT)


@router.get("/simulations/{id}/indicateurs", response_model=IndicateursOut)
def indicateurs_simulation(id: int):
    """KPIs (% gain km, coût)."""
    return _simulation_ou_404(id).indicateurs


@router.get("/tournees/{id}", response_model=FeuilleDeRoute)
def feuille_de_route(id: int):
    """Feuille de route d'un camion."""
    tournee = store.trouver_tournee(id)
    if tournee is None:
        raise HTTPException(status_code=404, detail=f"Tournée {id} introuvable")
    return FeuilleDeRoute(**tournee.model_dump(), depot=DEPOT)


@router.post("/seed", response_model=SeedOut)
def remplir_donnees_test():
    """Remplit la base de données de test (dev/test uniquement)."""
    if os.getenv("APP_ENV", "dev").lower() == "production":
        raise HTTPException(status_code=403, detail="Seed désactivé en production")
    store.reset()
    return SeedOut(
        message="Données de test chargées",
        nb_commandes=len(COMMANDES),
        nb_vehicules=len(VEHICULES),
    )


@router.delete("/simulations/{id}", response_model=MessageOut)
def supprimer_simulation(id: int):
    """Supprime une simulation (option)."""
    if not store.supprimer(id):
        raise HTTPException(status_code=404, detail=f"Simulation {id} introuvable")
    return MessageOut(message=f"Simulation {id} supprimée")
