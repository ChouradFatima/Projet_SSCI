"""Comparaison naïve vs optimisée."""


def _pct(avant: float, apres: float) -> float:
    return round((avant - apres) / avant * 100, 2) if avant else 0.0


def comparer(naive: dict, optimisee: dict) -> dict:
    """Gains de la tournée optimisée par rapport à la tournée naïve."""
    return {
        "gain_distance_km": round(naive["distance_totale"] - optimisee["distance_totale"], 2),
        "gain_distance_pct": _pct(naive["distance_totale"], optimisee["distance_totale"]),
        "gain_cout": round(naive["cout_total"] - optimisee["cout_total"], 2),
        "gain_cout_pct": _pct(naive["cout_total"], optimisee["cout_total"]),
        "vehicules_economises": naive["nb_vehicules"] - optimisee["nb_vehicules"],
    }
