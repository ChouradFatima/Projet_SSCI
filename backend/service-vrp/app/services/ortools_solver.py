"""Optimisation OR-Tools (capacité, coût)."""

from ortools.constraint_solver import pywrapcp, routing_enums_pb2

from app.config import settings
from app.schemas.vrp_schemas import CommandeIn, VehiculeIn
from app.services.types import Route

ECHELLE_POIDS = 100  # poids en centièmes de kg (OR-Tools travaille en entiers)
PENALITE = 100_000_000  # coût d'une commande non livrée (centimes de MAD)
PENALITE_URGENTE = 10 * PENALITE


def resoudre_ortools(
    commandes: list[CommandeIn],
    vehicules: list[VehiculeIn],
    distances_km: list[list[float]],
    temps_limite_s: float | None = None,
):
    """CVRP : minimise le coût (distance x coût/km du véhicule) sous contrainte de capacité.

    Retourne (routes, ids_commandes_non_affectees).
    """
    n = len(commandes) + 1
    nb_vehicules = len(vehicules)
    manager = pywrapcp.RoutingIndexManager(n, nb_vehicules, 0)
    routing = pywrapcp.RoutingModel(manager)

    # Coût d'un arc, propre à chaque véhicule (coût/km différent).
    def fabrique_cout(cout_km: float):
        facteur = max(cout_km, 0.01) * 100  # centimes de MAD

        def cout(i, j):
            return int(round(distances_km[manager.IndexToNode(i)][manager.IndexToNode(j)] * facteur))

        return cout

    for k, v in enumerate(vehicules):
        idx = routing.RegisterTransitCallback(fabrique_cout(v.cout_km))
        routing.SetArcCostEvaluatorOfVehicle(idx, k)

    # Contrainte de capacité.
    def demande(i):
        noeud = manager.IndexToNode(i)
        return 0 if noeud == 0 else int(round(commandes[noeud - 1].poids_total * ECHELLE_POIDS))

    idx_demande = routing.RegisterUnaryTransitCallback(demande)
    routing.AddDimensionWithVehicleCapacity(
        idx_demande, 0, [int(round(v.capacite * ECHELLE_POIDS)) for v in vehicules], True, "Capacite"
    )

    # Une commande peut rester non livrée (avec pénalité) plutôt que rendre le problème infaisable.
    for noeud in range(1, n):
        urgente = commandes[noeud - 1].urgente
        routing.AddDisjunction([manager.NodeToIndex(noeud)], PENALITE_URGENTE if urgente else PENALITE)

    params = pywrapcp.DefaultRoutingSearchParameters()
    params.first_solution_strategy = routing_enums_pb2.FirstSolutionStrategy.PATH_CHEAPEST_ARC
    params.local_search_metaheuristic = routing_enums_pb2.LocalSearchMetaheuristic.GUIDED_LOCAL_SEARCH
    limite = settings.SOLVER_TIME_LIMIT_S if temps_limite_s is None else temps_limite_s
    params.time_limit.FromMilliseconds(int(limite * 1000))

    solution = routing.SolveWithParameters(params)
    if solution is None:
        return [], [c.id_commande for c in commandes]

    routes: list[Route] = []
    servies: set[int] = set()
    for k, v in enumerate(vehicules):
        index = routing.Start(k)
        noeuds: list[int] = []
        while not routing.IsEnd(index):
            noeud = manager.IndexToNode(index)
            if noeud != 0:
                noeuds.append(noeud)
                servies.add(noeud)
            index = solution.Value(routing.NextVar(index))
        if noeuds:
            routes.append(Route(v.id_vehicule, v.capacite, v.cout_km, noeuds))

    non_affectees = [c.id_commande for i, c in enumerate(commandes, start=1) if i not in servies]
    return routes, non_affectees
