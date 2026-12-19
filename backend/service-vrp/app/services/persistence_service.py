"""Sauvegarde de Tournee et EtapeTournee en base de données."""

from collections.abc import Sequence
from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from app.db import models
from app.services.naive_solver import Tournee

TYPES_EN_BASE = {"NAIVE": "INITIALE", "OPTIMISEE": "OPTIMISEE"}


def sauvegarder_tournees(
    db: Session,
    id_simulation_vrp: int,
    tournees: Sequence[Tournee],
    heure_depart: datetime,
) -> list[models.Tournee]:
    """Ajoute les tournées à la transaction en cours ; l'appelant fait le commit."""
    lignes = [
        models.Tournee(
            id_simulation_vrp=id_simulation_vrp,
            type_tournee=TYPES_EN_BASE[tournee.type],
            id_vehicule=tournee.vehicule_id,
            heure_depart=heure_depart,
            charge_totale=tournee.charge_kg,
            distance_totale=round(tournee.distance_m / 1000, 2),
            duree_totale_min=round(tournee.duree_s / 60),
            cout_total=tournee.cout,
            etapes=[
                models.EtapeTournee(
                    ordre_passage=etape.ordre,
                    id_commande=etape.commande_id,
                    heure_arrivee=heure_depart + timedelta(seconds=etape.arrivee_s),
                )
                for etape in tournee.etapes
            ],
        )
        for tournee in tournees
    ]
    db.add_all(lignes)
    db.flush()
    return lignes
