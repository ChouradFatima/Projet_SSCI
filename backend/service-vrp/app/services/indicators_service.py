"""Calcul et sauvegarde des Indicateurs.

Fonctions pures : elles prennent les tournées naïves et optimisées d'une
simulation et renvoient les KPIs. Aucune dépendance à la base de données.
La sauvegarde dans la table `Indicateurs` sera branchée avec models.py.
"""

from typing import List

from app.schemas.vrp_schemas import IndicateursOut, TourneeOut


def calculer_gain_pct(avant: float, apres: float) -> float:
    """Gain en % : (avant - apres) / avant * 100. Renvoie 0.0 si avant <= 0."""
    if avant <= 0:
        return 0.0
    return round((avant - apres) / avant * 100, 2)


def calculer_indicateurs(
    naive: List[TourneeOut], optimisee: List[TourneeOut]
) -> IndicateursOut:
    """KPIs de comparaison naïve vs optimisée (km, coût, nombre de véhicules)."""
    km_naive = round(sum(t.distance_totale_km for t in naive), 2)
    km_opt = round(sum(t.distance_totale_km for t in optimisee), 2)
    cout_naive = round(sum(t.cout_total for t in naive), 2)
    cout_opt = round(sum(t.cout_total for t in optimisee), 2)

    return IndicateursOut(
        km_naive=km_naive,
        km_optimisee=km_opt,
        gain_km=round(km_naive - km_opt, 2),
        gain_km_pct=calculer_gain_pct(km_naive, km_opt),
        cout_naive=cout_naive,
        cout_optimisee=cout_opt,
        gain_cout=round(cout_naive - cout_opt, 2),
        gain_cout_pct=calculer_gain_pct(cout_naive, cout_opt),
        nb_vehicules_naive=len(naive),
        nb_vehicules_optimisee=len(optimisee),
    )
