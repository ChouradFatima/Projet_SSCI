"""Sauvegarde de Tournee et EtapeTournee en base de données."""

from datetime import datetime

from sqlalchemy.orm import Session

from app.db.models import (
    EtapeTournee,
    Indicateurs,
    MatriceDistanceTemps,
    SimulationCommande,
    SimulationVRP,
    Tournee,
)
from app.services.types import TourneeCalculee


def creer_simulation(db: Session, id_entrepot: int) -> SimulationVRP:
    sim = SimulationVRP(id_entrepot=id_entrepot, statut="EN_COURS", date_simulation=datetime.now())
    db.add(sim)
    db.flush()
    return sim


def sauvegarder_resultats(
    db: Session,
    sim: SimulationVRP,
    ids_commandes: list[int],
    matrice: dict,
    tournees_par_type: dict[str, list[TourneeCalculee]],
    indicateurs_par_type: dict[str, dict],
) -> SimulationVRP:
    """Enregistre commandes, matrice, tournées, étapes et indicateurs ; passe la simulation à TERMINEE."""
    for id_commande in ids_commandes:
        db.add(SimulationCommande(id_simulation_vrp=sim.id_simulation_vrp, id_commande=id_commande))

    db.add(
        MatriceDistanceTemps(
            id_simulation_vrp=sim.id_simulation_vrp,
            source=matrice["source"],
            distances=matrice["distances"],
            durees=matrice["durees"],
            noeuds=matrice["noeuds"],
        )
    )

    for type_tournee, tournees in tournees_par_type.items():
        for t in tournees:
            tournee = Tournee(
                id_simulation_vrp=sim.id_simulation_vrp,
                type_tournee=type_tournee,
                id_vehicule=t.id_vehicule,
                heure_depart=t.heure_depart,
                charge_totale=t.charge_totale,
                distance_totale=t.distance_totale,
                duree_totale_min=t.duree_totale_min,
                cout_total=t.cout_total,
            )
            tournee.etapes = [
                EtapeTournee(
                    ordre_passage=e.ordre_passage,
                    id_commande=e.id_commande,
                    heure_arrivee=e.heure_arrivee,
                    respecte_fenetre=e.respecte_fenetre,
                )
                for e in t.etapes
            ]
            db.add(tournee)
        db.add(Indicateurs(id_simulation_vrp=sim.id_simulation_vrp, type_tournee=type_tournee, **indicateurs_par_type[type_tournee]))

    sim.statut = "TERMINEE"
    db.commit()
    db.refresh(sim)
    return sim


def marquer_echec(db: Session, sim: SimulationVRP) -> None:
    sim.statut = "ECHOUEE"
    db.commit()
