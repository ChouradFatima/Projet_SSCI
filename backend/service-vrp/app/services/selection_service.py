"""Sélection et filtrage des commandes."""

from dataclasses import dataclass, field

from app.schemas.vrp_schemas import CommandeIn, OptimisationRequest, VehiculeIn


@dataclass
class Selection:
    commandes: list[CommandeIn]
    vehicules: list[VehiculeIn]
    rejetees: list[dict] = field(default_factory=list)


def selectionner(req: OptimisationRequest) -> Selection:
    """Garde les véhicules disponibles et les commandes transportables.

    Les doublons d'identifiant sont ignorés ; les commandes plus lourdes que le plus
    gros véhicule sont rejetées (elles ne pourront jamais être livrées).
    """
    vus: set[int] = set()
    vehicules = []
    for v in sorted(req.vehicules, key=lambda v: v.id_vehicule):
        if v.disponible and v.id_vehicule not in vus:
            vus.add(v.id_vehicule)
            vehicules.append(v)
    if not vehicules:
        raise ValueError("Aucun véhicule disponible")

    cap_max = max(v.capacite for v in vehicules)
    commandes, rejetees, vues = [], [], set()
    for c in sorted(req.commandes, key=lambda c: c.id_commande):
        if c.id_commande in vues:
            continue
        vues.add(c.id_commande)
        if c.poids_total > cap_max:
            rejetees.append({"id_commande": c.id_commande, "raison": "POIDS_SUPERIEUR_CAPACITE_MAX"})
        else:
            commandes.append(c)
    if not commandes:
        raise ValueError("Aucune commande transportable")
    return Selection(commandes=commandes, vehicules=vehicules, rejetees=rejetees)
