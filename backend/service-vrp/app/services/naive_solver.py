"""Calcul de la tournée naïve.

Stratégie de référence : on prend les commandes dans l'ordre de réception et on remplit
un véhicule après l'autre jusqu'à saturation de sa capacité. Aucun réordonnancement.
"""

from app.schemas.vrp_schemas import CommandeIn, VehiculeIn
from app.services.types import Route


def resoudre_naif(commandes: list[CommandeIn], vehicules: list[VehiculeIn]):
    """Retourne (routes, ids_commandes_non_affectees)."""
    routes: list[Route] = []
    non_affectees: list[int] = []
    i_veh = 0
    courant: Route | None = None
    restant = 0.0

    for noeud, c in enumerate(commandes, start=1):
        while True:
            if i_veh >= len(vehicules):
                non_affectees.append(c.id_commande)
                break
            if courant is None:
                v = vehicules[i_veh]
                courant = Route(v.id_vehicule, v.capacite, v.cout_km)
                restant = v.capacite
            if c.poids_total <= restant:
                courant.noeuds.append(noeud)
                restant -= c.poids_total
                break
            if courant.noeuds:
                routes.append(courant)
            courant = None
            i_veh += 1

    if courant is not None and courant.noeuds:
        routes.append(courant)
    return routes, non_affectees
