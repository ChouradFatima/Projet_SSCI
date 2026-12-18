"""Calcul et sauvegarde des Indicateurs."""

from datetime import datetime, timedelta

from app.config import settings
from app.schemas.vrp_schemas import CommandeIn
from app.services.types import EtapeCalculee, Route, TourneeCalculee


def evaluer_route(
    route: Route,
    commandes: list[CommandeIn],
    distances_km: list[list[float]],
    durees_min: list[list[float]],
    heure_depart: datetime,
    type_tournee: str,
    service_min: int | None = None,
) -> TourneeCalculee:
    """Calcule distance, durée, coût, charge et heures de passage d'une route.

    Si le camion arrive avant le début d'une fenêtre horaire, il attend l'ouverture.
    """
    service = settings.SERVICE_MIN if service_min is None else service_min
    sequence = [0, *route.noeuds, 0]
    distance = 0.0
    charge = 0.0
    courant = heure_depart
    etapes: list[EtapeCalculee] = []

    for a, b in zip(sequence, sequence[1:]):
        distance += distances_km[a][b]
        courant += timedelta(minutes=durees_min[a][b])
        if b == 0:
            continue
        c = commandes[b - 1]
        respecte = None
        if c.debut_fenetre or c.fin_fenetre:
            if c.debut_fenetre and courant < c.debut_fenetre:
                courant = c.debut_fenetre  # attente à l'ouverture
            respecte = c.fin_fenetre is None or courant <= c.fin_fenetre
        etapes.append(EtapeCalculee(len(etapes) + 1, c.id_commande, courant, respecte))
        charge += c.poids_total
        courant += timedelta(minutes=service)

    return TourneeCalculee(
        type_tournee=type_tournee,
        id_vehicule=route.id_vehicule,
        capacite=route.capacite,
        heure_depart=heure_depart,
        charge_totale=round(charge, 2),
        distance_totale=round(distance, 2),
        duree_totale_min=int(round((courant - heure_depart).total_seconds() / 60)),
        cout_total=round(distance * route.cout_km, 2),
        etapes=etapes,
    )


def calculer_indicateurs(tournees: list[TourneeCalculee]) -> dict:
    """Les 5 mesures attendues : distance, coût, nb véhicules, capacités, fenêtres."""
    fenetres = [e.respecte_fenetre for t in tournees for e in t.etapes if e.respecte_fenetre is not None]
    taux = 100.0 if not fenetres else round(100 * sum(fenetres) / len(fenetres), 2)
    return {
        "distance_totale": round(sum(t.distance_totale for t in tournees), 2),
        "cout_total": round(sum(t.cout_total for t in tournees), 2),
        "nb_vehicules": len(tournees),
        "respect_capacites": all(t.charge_totale <= t.capacite + 1e-9 for t in tournees),
        "taux_respect_fenetres": taux,
    }
