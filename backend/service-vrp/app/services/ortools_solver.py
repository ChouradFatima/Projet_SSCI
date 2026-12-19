"""Optimisation OR-Tools (capacité, coût)."""

from collections.abc import Sequence

from ortools.constraint_solver import pywrapcp, routing_enums_pb2

from app.services.naive_solver import (
    Commande,
    Matrice,
    Tournee,
    Vehicule,
    construire_tournee,
    verifier_matrices,
)


def resoudre_ortools(
    commandes: Sequence[Commande],
    vehicules: Sequence[Vehicule],
    distance_matrix: Matrice,
    duration_matrix: Matrice,
    time_limit_s: int = 5,
) -> list[Tournee]:
    
    verifier_matrices(len(commandes), distance_matrix, duration_matrix)
    if not commandes:
        return []
    aucune_solution = ValueError(
        "Aucune solution : capacité de la flotte insuffisante ou temps de calcul écoulé."
    )
    if not vehicules:
        raise aucune_solution

    manager = pywrapcp.RoutingIndexManager(len(distance_matrix), len(vehicules), 0)
    routing = pywrapcp.RoutingModel(manager)

    
    for v, vehicule in enumerate(vehicules):
        centimes_km = _centiemes(vehicule.cout_km)
        couts = [[metres * centimes_km for metres in ligne] for ligne in distance_matrix]
        routing.SetArcCostEvaluatorOfVehicle(routing.RegisterTransitMatrix(couts), v)

    poids = [0] + [_centiemes(commande.poids_kg) for commande in commandes]
    routing.AddDimensionWithVehicleCapacity(
        routing.RegisterUnaryTransitVector(poids),
        0,
        [_centiemes(vehicule.capacite_kg) for vehicule in vehicules],
        True,
        "Capacite",
    )

    parametres = pywrapcp.DefaultRoutingSearchParameters()
    parametres.first_solution_strategy = (
        routing_enums_pb2.FirstSolutionStrategy.PATH_CHEAPEST_ARC
    )
    parametres.local_search_metaheuristic = (
        routing_enums_pb2.LocalSearchMetaheuristic.GUIDED_LOCAL_SEARCH
    )
    parametres.time_limit.FromSeconds(time_limit_s)

    solution = routing.SolveWithParameters(parametres)
    if solution is None:
        raise aucune_solution

    tournees: list[Tournee] = []
    for v, vehicule in enumerate(vehicules):
        arrets: list[int] = []
        index = solution.Value(routing.NextVar(routing.Start(v)))
        while not routing.IsEnd(index):
            arrets.append(manager.IndexToNode(index))
            index = solution.Value(routing.NextVar(index))
        if arrets:
            tournees.append(
                construire_tournee(
                    "OPTIMISEE", vehicule, arrets, commandes, distance_matrix, duration_matrix
                )
            )
    return tournees


def _centiemes(valeur: float) -> int:
    return round(valeur * 100)
