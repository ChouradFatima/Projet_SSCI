"""Routes de l'API VRP."""

from fastapi import APIRouter

router = APIRouter(prefix="/api/vrp", tags=["vrp"])


@router.post("/optimiser")
def lancer_optimisation():
    """Lance le calcul (naïve + optimisée) et sauvegarde la simulation."""
    raise NotImplementedError


@router.get("/simulations")
def historique_simulations():
    """Historique des simulations."""
    raise NotImplementedError


@router.get("/simulations/{id}")
def detail_simulation(id: int):
    """Détails de la simulation (Naïve / Optimisée)."""
    raise NotImplementedError


@router.get("/simulations/{id}/carte")
def carte_simulation(id: int):
    """Coordonnées et tracés pour Leaflet."""
    raise NotImplementedError


@router.get("/simulations/{id}/indicateurs")
def indicateurs_simulation(id: int):
    """KPIs (% gain km, coût)."""
    raise NotImplementedError


@router.get("/tournees/{id}")
def feuille_de_route(id: int):
    """Feuille de route d'un camion."""
    raise NotImplementedError


@router.post("/seed")
def remplir_donnees_test():
    """Remplit la base de données de test (dev/test uniquement)."""
    raise NotImplementedError


@router.delete("/simulations/{id}")
def supprimer_simulation(id: int):
    """Supprime une simulation (option)."""
    raise NotImplementedError
