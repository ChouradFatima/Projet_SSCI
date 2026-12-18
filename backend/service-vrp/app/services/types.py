"""Structures de données internes partagées par les services de calcul.

Convention : le noeud 0 est le dépôt ; la commande d'indice i (0-based) est le noeud i + 1.
"""

from dataclasses import dataclass, field


@dataclass
class Route:
    id_vehicule: int
    capacite: float
    cout_km: float
    noeuds: list[int] = field(default_factory=list)  # indices de noeuds (>= 1), dépôt exclu
