"""Calcul des Indicateurs d'une liste de tournées.

Travaille directement sur les `Tournee` renvoyées par les solveurs
(naive_solver.Tournee : distances en mètres, durées en secondes).
"""

from collections.abc import Mapping, Sequence
from datetime import datetime
from typing import Optional

from app.services.naive_solver import Tournee


def respecte_fenetre(
    arrivee: datetime, debut: Optional[datetime], fin: Optional[datetime]
) -> Optional[bool]:
    """True/False si la commande a une fenêtre horaire, None sinon.

    Arriver avant l'ouverture n'est pas une faute : le camion attend l'ouverture.
    """
    if debut is None and fin is None:
        return None
    effectif = max(arrivee, debut) if debut else arrivee
    return fin is None or effectif <= fin


def calculer_indicateurs(
    tournees: Sequence[Tournee],
    capacites: Mapping[int, float],
    respects_fenetres: Sequence[Optional[bool]] = (),
) -> dict:
    """Les 5 mesures attendues : distance, coût, nb véhicules, capacités, fenêtres.

    `capacites` : id_vehicule -> capacité (kg).
    `respects_fenetres` : un booléen par arrêt ayant une fenêtre (None ignoré).
    """
    fenetres = [r for r in respects_fenetres if r is not None]
    taux = 100.0 if not fenetres else round(100 * sum(fenetres) / len(fenetres), 2)
    return {
        "distance_totale": round(sum(t.distance_m for t in tournees) / 1000, 2),
        "cout_total": round(sum(t.cout for t in tournees), 2),
        "nb_vehicules": len(tournees),
        "respect_capacites": all(t.charge_kg <= capacites[t.vehicule_id] + 1e-9 for t in tournees),
        "taux_respect_fenetres": taux,
    }
