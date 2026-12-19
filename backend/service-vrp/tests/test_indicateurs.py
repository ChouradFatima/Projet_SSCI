"""Tests unitaires des indicateurs (sans base de données ni OR-Tools)."""

from datetime import datetime

from app.services.comparison_service import comparer
from app.services.indicators_service import calculer_indicateurs, respecte_fenetre
from app.services.naive_solver import Etape, Tournee


def _h(heure: int, minute: int = 0) -> datetime:
    return datetime(2026, 12, 19, heure, minute)


def _tournee(vehicule_id: int, distance_m: int, cout: float, charge_kg: float) -> Tournee:
    return Tournee(
        type="NAIVE",
        vehicule_id=vehicule_id,
        etapes=[Etape(1, 1, 600)],
        distance_m=distance_m,
        duree_s=1200,
        charge_kg=charge_kg,
        cout=cout,
    )


# --- fenêtres horaires -------------------------------------------------------
def test_sans_fenetre_renvoie_none():
    assert respecte_fenetre(_h(9), None, None) is None


def test_dans_la_fenetre():
    assert respecte_fenetre(_h(9), _h(8), _h(12)) is True


def test_apres_la_fermeture():
    assert respecte_fenetre(_h(13), _h(8), _h(12)) is False


def test_arrivee_avant_ouverture_le_camion_attend():
    assert respecte_fenetre(_h(7), _h(8), _h(12)) is True


def test_fenetre_ouverte_a_droite():
    assert respecte_fenetre(_h(23), _h(8), None) is True


# --- indicateurs -------------------------------------------------------------
def test_calculer_indicateurs():
    tournees = [_tournee(1, 12_340, 14.81, 400), _tournee(2, 5_000, 4.5, 100)]
    ind = calculer_indicateurs(tournees, {1: 500, 2: 300}, [True, False, None, True])
    assert ind["distance_totale"] == 17.34  # mètres -> km
    assert ind["cout_total"] == 19.31
    assert ind["nb_vehicules"] == 2
    assert ind["respect_capacites"] is True
    assert ind["taux_respect_fenetres"] == 66.67  # 2 sur 3 (le None est ignoré)


def test_capacite_depassee_detectee():
    ind = calculer_indicateurs([_tournee(1, 1000, 1.0, 600)], {1: 500})
    assert ind["respect_capacites"] is False


def test_aucune_fenetre_donne_100_pct():
    ind = calculer_indicateurs([_tournee(1, 1000, 1.0, 100)], {1: 500}, [None, None])
    assert ind["taux_respect_fenetres"] == 100.0


# --- gains -------------------------------------------------------------------
def test_comparer_gains():
    naive = {"distance_totale": 100.0, "cout_total": 200.0, "nb_vehicules": 3}
    opt = {"distance_totale": 75.0, "cout_total": 150.0, "nb_vehicules": 2}
    gain = comparer(naive, opt)
    assert gain["gain_distance_km"] == 25.0
    assert gain["gain_distance_pct"] == 25.0
    assert gain["gain_cout_pct"] == 25.0
    assert gain["vehicules_economises"] == 1


def test_comparer_sans_distance_naive_pas_de_division_par_zero():
    zero = {"distance_totale": 0.0, "cout_total": 0.0, "nb_vehicules": 0}
    assert comparer(zero, zero)["gain_distance_pct"] == 0.0
