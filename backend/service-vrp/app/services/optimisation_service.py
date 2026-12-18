"""Orchestration d'une simulation : sélection, matrice, solveurs, indicateurs, sauvegarde."""

from datetime import date, datetime, time

from sqlalchemy.orm import Session

from app.db.models import SimulationVRP
from app.schemas.vrp_schemas import OptimisationRequest
from app.services import persistence_service as persistence
from app.services.comparison_service import comparer
from app.services.distance_service import calculer_matrice
from app.services.indicators_service import calculer_indicateurs, evaluer_route
from app.services.naive_solver import resoudre_naif
from app.services.ortools_solver import resoudre_ortools
from app.services.selection_service import selectionner


def executer_simulation(db: Session, req: OptimisationRequest) -> tuple[SimulationVRP, list[dict]]:
    """Lance la tournée naïve et la tournée optimisée, sauvegarde tout.

    Retourne (simulation, commandes_non_affectees).
    Lève ValueError si aucune simulation n'est possible (aucun véhicule / commande).
    """
    sel = selectionner(req)  # ValueError avant toute écriture en base
    sim = persistence.creer_simulation(db, req.depot.id_entrepot)
    try:
        commandes, vehicules = sel.commandes, sel.vehicules
        points = [(req.depot.latitude, req.depot.longitude)] + [(c.latitude, c.longitude) for c in commandes]
        distances, durees, source = calculer_matrice(points, req.vitesse_moyenne_kmh)
        heure_depart = req.heure_depart or datetime.combine(date.today(), time(8, 0))

        routes_naives, non_naives = resoudre_naif(commandes, vehicules)
        routes_opt, non_opt = resoudre_ortools(commandes, vehicules, distances)
        if not routes_opt:
            raise ValueError("Aucune tournée réalisable")

        tournees = {
            "INITIALE": [evaluer_route(r, commandes, distances, durees, heure_depart, "INITIALE") for r in routes_naives],
            "OPTIMISEE": [evaluer_route(r, commandes, distances, durees, heure_depart, "OPTIMISEE") for r in routes_opt],
        }
        indicateurs = {k: calculer_indicateurs(v) for k, v in tournees.items()}

        noeuds = [{"type": "DEPOT", "id": req.depot.id_entrepot, "latitude": req.depot.latitude, "longitude": req.depot.longitude}]
        noeuds += [
            {"type": "COMMANDE", "id": c.id_commande, "latitude": c.latitude, "longitude": c.longitude}
            for c in commandes
        ]
        persistence.sauvegarder_resultats(
            db,
            sim,
            ids_commandes=[c.id_commande for c in commandes],
            matrice={"source": source, "distances": distances, "durees": durees, "noeuds": noeuds},
            tournees_par_type=tournees,
            indicateurs_par_type=indicateurs,
        )
    except Exception:
        db.rollback()
        sim = db.get(SimulationVRP, sim.id_simulation_vrp)
        if sim is not None:
            persistence.marquer_echec(db, sim)
        raise

    non_affectees = list(sel.rejetees)
    non_affectees += [{"id_commande": i, "raison": "NON_AFFECTEE_OPTIMISEE"} for i in non_opt]
    return sim, non_affectees


def comparaison_depuis_indicateurs(indicateurs: list) -> dict | None:
    """Calcule les gains à partir des lignes Indicateurs lues en base."""
    par_type = {
        i.type_tournee: {
            "distance_totale": float(i.distance_totale or 0),
            "cout_total": float(i.cout_total or 0),
            "nb_vehicules": i.nb_vehicules or 0,
        }
        for i in indicateurs
    }
    if "INITIALE" in par_type and "OPTIMISEE" in par_type:
        return comparer(par_type["INITIALE"], par_type["OPTIMISEE"])
    return None
