"""Comparaison naïve vs optimisée.

Assemble les résultats d'une simulation (tournées naïves + optimisées) dans les
schémas de sortie de l'API : détail, résumé d'historique et données de carte.
Fonctions pures, indépendantes de la base de données.
"""

from datetime import datetime
from typing import List, Optional

from app.schemas.vrp_schemas import (
    CarteOut,
    PointCarte,
    PointGPS,
    SimulationDetail,
    SimulationResume,
    StatutSimulation,
    TourneeOut,
    TraceTournee,
)
from app.services.indicators_service import calculer_indicateurs

# Une couleur par camion (cyclique) pour les tracés Leaflet.
COULEURS = ["#e6194b", "#3cb44b", "#4363d8", "#f58231", "#911eb4", "#008080"]


def comparer(
    *,
    id: int,
    nom: Optional[str],
    date_creation: datetime,
    statut: StatutSimulation,
    naive: List[TourneeOut],
    optimisee: List[TourneeOut],
) -> SimulationDetail:
    """Construit le détail d'une simulation avec ses indicateurs."""
    nb_commandes = sum(len(t.etapes) for t in optimisee)
    return SimulationDetail(
        id=id,
        nom=nom,
        date_creation=date_creation,
        statut=statut,
        nb_commandes=nb_commandes,
        naive=naive,
        optimisee=optimisee,
        indicateurs=calculer_indicateurs(naive, optimisee),
    )


def resumer(detail: SimulationDetail) -> SimulationResume:
    """Ligne d'historique à partir du détail d'une simulation."""
    ind = detail.indicateurs
    return SimulationResume(
        id=detail.id,
        nom=detail.nom,
        date_creation=detail.date_creation,
        statut=detail.statut,
        nb_commandes=detail.nb_commandes,
        gain_km_pct=ind.gain_km_pct if ind else None,
        gain_cout_pct=ind.gain_cout_pct if ind else None,
    )


def _tracer(tournees: List[TourneeOut], depot: PointGPS) -> List[TraceTournee]:
    traces = []
    for i, t in enumerate(tournees):
        points = [PointCarte(lat=depot.lat, lng=depot.lng, ordre=0, libelle="Dépôt")]
        points += [
            PointCarte(lat=e.lat, lng=e.lng, ordre=e.ordre, libelle=e.client)
            for e in sorted(t.etapes, key=lambda e: e.ordre)
        ]
        # Aller-retour : le camion revient au dépôt.
        trace = [[p.lat, p.lng] for p in points] + [[depot.lat, depot.lng]]
        traces.append(
            TraceTournee(
                id_tournee=t.id,
                vehicule=t.vehicule.immatriculation if t.vehicule else None,
                couleur=COULEURS[i % len(COULEURS)],
                points=points,
                trace=trace,
            )
        )
    return traces


def construire_carte(detail: SimulationDetail, depot: PointGPS) -> CarteOut:
    """Données de carte (marqueurs + polylignes) naïve et optimisée."""
    return CarteOut(
        id_simulation=detail.id,
        depot=depot,
        naive=_tracer(detail.naive, depot),
        optimisee=_tracer(detail.optimisee, depot),
    )
