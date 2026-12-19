"""Calcul de la tournée naïve.

Définit aussi le contrat de données partagé avec ortools_solver.
"""

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Literal

TypeTournee = Literal["NAIVE", "OPTIMISEE"]
Matrice = Sequence[Sequence[int]]


@dataclass(frozen=True, slots=True)
class Commande:
    id: int
    poids_kg: float


@dataclass(frozen=True, slots=True)
class Vehicule:
    id: int
    capacite_kg: float
    cout_km: float


@dataclass(frozen=True, slots=True)
class Etape:
    ordre: int 
    commande_id: int
    arrivee_s: int  


@dataclass(frozen=True, slots=True)
class Tournee:
    
    type: TypeTournee
    vehicule_id: int
    etapes: list[Etape]
    distance_m: int
    duree_s: int
    charge_kg: float
    cout: float


def resoudre_naif(
    commandes: Sequence[Commande],
    vehicules: Sequence[Vehicule],
    distance_matrix: Matrice,
    duration_matrix: Matrice,
) -> list[Tournee]:
    
    verifier_matrices(len(commandes), distance_matrix, duration_matrix)

    arrets: list[list[int]] = [[] for _ in vehicules]
    charges = [0.0] * len(vehicules)
    for index, commande in enumerate(commandes, start=1):
        for v, vehicule in enumerate(vehicules):
            
            charge = round(charges[v] + commande.poids_kg, 2)
            if charge <= vehicule.capacite_kg:
                arrets[v].append(index)
                charges[v] = charge
                break
        else:
            raise ValueError(
                f"Capacite insuffisante : la commande {commande.id} "
                f"({commande.poids_kg} kg) ne tient dans aucun camion."
            )

    return [
        construire_tournee(
            "NAIVE", vehicule, indices, commandes, distance_matrix, duration_matrix
        )
        for vehicule, indices in zip(vehicules, arrets)
        if indices
    ]


def verifier_matrices(nb_commandes: int, *matrices: Matrice) -> None:
    taille = nb_commandes + 1
    for matrice in matrices:
        if len(matrice) != taille or any(len(ligne) != taille for ligne in matrice):
            raise ValueError(f"Matrice invalide : taille {taille}x{taille} attendue.")


def construire_tournee(
    type_tournee: TypeTournee,
    vehicule: Vehicule,
    indices: Sequence[int],
    commandes: Sequence[Commande],
    distance_matrix: Matrice,
    duration_matrix: Matrice,
) -> Tournee:
    """Calcule les totaux d'un trajet ; `indices` = arrets dans l'ordre, sans le depot."""
    etapes: list[Etape] = []
    distance_m = duree_s = precedent = 0
    for ordre, index in enumerate(indices, start=1):
        distance_m += distance_matrix[precedent][index]
        duree_s += duration_matrix[precedent][index]
        etapes.append(Etape(ordre, commandes[index - 1].id, duree_s))
        precedent = index
    distance_m += distance_matrix[precedent][0]
    duree_s += duration_matrix[precedent][0]

    return Tournee(
        type=type_tournee,
        vehicule_id=vehicule.id,
        etapes=etapes,
        distance_m=distance_m,
        duree_s=duree_s,
        charge_kg=round(sum(commandes[i - 1].poids_kg for i in indices), 2),
        cout=round(distance_m / 1000 * vehicule.cout_km, 2),
    )
