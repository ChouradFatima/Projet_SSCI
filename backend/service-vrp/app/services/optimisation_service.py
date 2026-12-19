"""Orchestration d'une simulation : sélection, matrice, solveurs, indicateurs, sauvegarde."""

from datetime import date, datetime, time

from sqlalchemy.orm import Session

from app.config import settings
from app.db.models import Indicateurs, MatriceDistanceTemps, SimulationCommande, SimulationVRP
from app.schemas.vrp_schemas import OptimisationRequest
from app.services.comparison_service import comparer
from app.services.distance_service import calculer_matrice
from app.services.indicators_service import calculer_indicateurs, respecte_fenetre
from app.services.naive_solver import Commande, Vehicule, resoudre_naif
from app.services.ortools_solver import resoudre_ortools
from app.services.persistence_service import TYPES_EN_BASE, sauvegarder_tournees
from app.services.selection_service import selectionner


def executer_simulation(db: Session, req: OptimisationRequest) -> tuple[SimulationVRP, list[dict]]:
    """Lance la tournée naïve et la tournée optimisée, sauvegarde tout.

    Retourne (simulation, commandes_non_affectees).
    Lève ValueError (rien n'est écrit en base) si aucune simulation n'est possible :
    aucun véhicule ou commande, capacité de la flotte insuffisante, pas de solution.
    """
    sel = selectionner(req)
    commandes_in, vehicules_in = sel.commandes, sel.vehicules

    # Matrice : le noeud 0 est le dépôt, la commande i (0-based) est le noeud i + 1.
    points = [(req.depot.latitude, req.depot.longitude)]
    points += [(c.latitude, c.longitude) for c in commandes_in]
    distances_km, durees_min, source = calculer_matrice(points, req.vitesse_moyenne_kmh)
    # Les solveurs travaillent en mètres et en secondes (entiers).
    distances_m = [[round(d * 1000) for d in ligne] for ligne in distances_km]
    durees_s = [[round(m * 60) for m in ligne] for ligne in durees_min]

    commandes = [Commande(c.id_commande, c.poids_total) for c in commandes_in]
    vehicules = [Vehicule(v.id_vehicule, v.capacite, v.cout_km) for v in vehicules_in]
    # Les solveurs lèvent ValueError s'ils ne trouvent pas de solution : on n'a encore rien écrit.
    naives = resoudre_naif(commandes, vehicules, distances_m, durees_s)
    optimisees = resoudre_ortools(
        commandes, vehicules, distances_m, durees_s, max(1, round(settings.SOLVER_TIME_LIMIT_S))
    )

    heure_depart = req.heure_depart or datetime.combine(date.today(), time(8, 0))
    capacites = {v.id_vehicule: v.capacite for v in vehicules_in}
    fenetres = {c.id_commande: (c.debut_fenetre, c.fin_fenetre) for c in commandes_in}
    noeuds = [
        {"type": "DEPOT", "id": req.depot.id_entrepot, "latitude": req.depot.latitude, "longitude": req.depot.longitude}
    ]
    noeuds += [
        {"type": "COMMANDE", "id": c.id_commande, "latitude": c.latitude, "longitude": c.longitude}
        for c in commandes_in
    ]

    sim = SimulationVRP(id_entrepot=req.depot.id_entrepot, statut="EN_COURS")
    db.add(sim)
    try:
        db.flush()
        db.add_all(SimulationCommande(id_simulation_vrp=sim.id_simulation_vrp, id_commande=c.id) for c in commandes)
        db.add(
            MatriceDistanceTemps(
                source=source,
                distances=distances_km,
                durees=durees_min,
                noeuds=noeuds,
                id_simulation_vrp=sim.id_simulation_vrp,
            )
        )
        for solveur_tournees in (naives, optimisees):
            if not solveur_tournees:
                continue
            type_en_base = TYPES_EN_BASE[solveur_tournees[0].type]
            lignes = sauvegarder_tournees(db, sim.id_simulation_vrp, solveur_tournees, heure_depart)
            respects = []
            for ligne in lignes:
                for etape in ligne.etapes:
                    debut, fin = fenetres[etape.id_commande]
                    etape.respecte_fenetre = respecte_fenetre(etape.heure_arrivee, debut, fin)
                    respects.append(etape.respecte_fenetre)
            db.add(
                Indicateurs(
                    type_tournee=type_en_base,
                    id_simulation_vrp=sim.id_simulation_vrp,
                    **calculer_indicateurs(solveur_tournees, capacites, respects),
                )
            )
        sim.statut = "TERMINEE"
        db.commit()
    except Exception:
        db.rollback()
        raise
    db.refresh(sim)
    return sim, list(sel.rejetees)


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
