"""Routes de l'API VRP."""

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db.models import Indicateurs, MatriceDistanceTemps, SimulationCommande, SimulationVRP, Tournee
from app.config import settings
from app.db.seed import donnees_demo
from app.schemas.vrp_schemas import (
    CarteOut,
    GainOut,
    IndicateursComparaisonOut,
    IndicateursOut,
    OptimisationRequest,
    ResultatOut,
    SimulationOut,
    SimulationResumeOut,
    TourneeOut,
)
from app.services.optimisation_service import comparaison_depuis_indicateurs, executer_simulation

router = APIRouter(prefix="/api/vrp", tags=["vrp"])
# Contrat d'API commun à toutes les équipes : POST /api/optimization/routes
router_optimisation = APIRouter(prefix="/api/optimization", tags=["optimisation"])


def _charger_simulation(db: Session, id_simulation: int) -> SimulationVRP:
    sim = db.get(SimulationVRP, id_simulation)
    if sim is None:
        raise HTTPException(status_code=404, detail=f"Simulation {id_simulation} introuvable")
    return sim


def _resultat(sim: SimulationVRP, type_tournee: str) -> ResultatOut:
    indic = next((i for i in sim.indicateurs if i.type_tournee == type_tournee), None)
    tournees = [t for t in sim.tournees if t.type_tournee == type_tournee]
    return ResultatOut(
        indicateurs=IndicateursOut.model_validate(indic) if indic else None,
        tournees=[TourneeOut.model_validate(t) for t in tournees],
    )


def _construire_sortie(sim: SimulationVRP, non_affectees: list[dict] | None = None) -> SimulationOut:
    gain = comparaison_depuis_indicateurs(sim.indicateurs)
    return SimulationOut(
        id_simulation_vrp=sim.id_simulation_vrp,
        date_simulation=sim.date_simulation,
        statut=sim.statut,
        id_entrepot=sim.id_entrepot,
        source_matrice=sim.matrice.source if sim.matrice else None,
        initiale=_resultat(sim, "INITIALE"),
        optimisee=_resultat(sim, "OPTIMISEE"),
        gain=GainOut(**gain) if gain else None,
        non_affectees=non_affectees or [],
    )


def _lancer(req: OptimisationRequest, db: Session) -> SimulationOut:
    try:
        sim, non_affectees = executer_simulation(db, req)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return _construire_sortie(sim, non_affectees)


@router.post("/optimiser", response_model=SimulationOut, status_code=201)
def lancer_optimisation(req: OptimisationRequest, db: Session = Depends(get_db)):
    """Lance le calcul (naïve + optimisée) et sauvegarde la simulation."""
    return _lancer(req, db)


@router_optimisation.post("/routes", response_model=SimulationOut, status_code=201)
def optimiser_routes(req: OptimisationRequest, db: Session = Depends(get_db)):
    """Envoie les commandes et véhicules, retourne les tournées optimisées."""
    return _lancer(req, db)


@router.get("/simulations", response_model=list[SimulationResumeOut])
def historique_simulations(db: Session = Depends(get_db)):
    """Historique des simulations (la plus récente d'abord)."""
    nb_commandes = dict(
        db.query(SimulationCommande.id_simulation_vrp, func.count()).group_by(SimulationCommande.id_simulation_vrp).all()
    )
    resultats = []
    for sim in db.query(SimulationVRP).order_by(SimulationVRP.id_simulation_vrp.desc()).all():
        gain = comparaison_depuis_indicateurs(sim.indicateurs)
        resultats.append(
            SimulationResumeOut(
                id_simulation_vrp=sim.id_simulation_vrp,
                date_simulation=sim.date_simulation,
                statut=sim.statut,
                id_entrepot=sim.id_entrepot,
                nb_commandes=nb_commandes.get(sim.id_simulation_vrp, 0),
                gain_distance_pct=gain["gain_distance_pct"] if gain else None,
                gain_cout_pct=gain["gain_cout_pct"] if gain else None,
            )
        )
    return resultats


@router.get("/simulations/{id}", response_model=SimulationOut)
def detail_simulation(id: int, db: Session = Depends(get_db)):
    """Détails de la simulation (Naïve / Optimisée)."""
    return _construire_sortie(_charger_simulation(db, id))


@router.get("/simulations/{id}/carte", response_model=CarteOut)
def carte_simulation(id: int, db: Session = Depends(get_db)):
    """Coordonnées et tracés pour Leaflet."""
    sim = _charger_simulation(db, id)
    matrice: MatriceDistanceTemps | None = sim.matrice
    if matrice is None:
        raise HTTPException(status_code=404, detail="Aucune donnée cartographique pour cette simulation")
    depot = next(n for n in matrice.noeuds if n["type"] == "DEPOT")
    commandes = {n["id"]: n for n in matrice.noeuds if n["type"] == "COMMANDE"}

    tournees = []
    for t in sim.tournees:
        points = [
            {
                "ordre": e.ordre_passage,
                "id_commande": e.id_commande,
                "latitude": commandes[e.id_commande]["latitude"],
                "longitude": commandes[e.id_commande]["longitude"],
            }
            for e in t.etapes
        ]
        depart = [depot["latitude"], depot["longitude"]]
        tournees.append(
            {
                "id_tournee": t.id_tournee,
                "type_tournee": t.type_tournee,
                "id_vehicule": t.id_vehicule,
                "points": points,
                # Polyligne dépôt -> arrêts -> dépôt, prête pour L.polyline([...])
                "trace": [depart, *[[p["latitude"], p["longitude"]] for p in points], depart],
            }
        )
    return {"depot": depot, "tournees": tournees}


@router.get("/simulations/{id}/indicateurs", response_model=IndicateursComparaisonOut)
def indicateurs_simulation(id: int, db: Session = Depends(get_db)):
    """KPIs (% gain km, coût)."""
    sim = _charger_simulation(db, id)
    gain = comparaison_depuis_indicateurs(sim.indicateurs)
    return {
        "initiale": _resultat(sim, "INITIALE").indicateurs,
        "optimisee": _resultat(sim, "OPTIMISEE").indicateurs,
        "gain": gain,
    }


@router.get("/tournees/{id}", response_model=TourneeOut)
def feuille_de_route(id: int, db: Session = Depends(get_db)):
    """Feuille de route d'un camion."""
    tournee = db.get(Tournee, id)
    if tournee is None:
        raise HTTPException(status_code=404, detail=f"Tournée {id} introuvable")
    return TourneeOut.model_validate(tournee)


@router.post("/seed", response_model=SimulationOut, status_code=201)
def remplir_donnees_test(db: Session = Depends(get_db)):
    """Remplit la base de données de test (dev/test uniquement)."""
    if settings.APP_ENV.lower() == "production":
        raise HTTPException(status_code=403, detail="Seed désactivé en production")
    return _lancer(donnees_demo(), db)


@router.delete("/simulations/{id}", status_code=204)
def supprimer_simulation(id: int, db: Session = Depends(get_db)):
    """Supprime une simulation (option)."""
    sim = _charger_simulation(db, id)
    db.delete(sim)
    db.commit()
    return Response(status_code=204)
