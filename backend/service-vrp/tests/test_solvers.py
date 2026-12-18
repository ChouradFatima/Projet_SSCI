"""Tests des solveurs (naïf et OR-Tools)."""


import pytest

from app.services.naive_solver import (
    Commande,
    Etape,
    Tournee,
    Vehicule,
    resoudre_naif,
)

# Dépôt (index 0) + 6 commandes réparties en deux zones : les commandes impaires
# à l'est, les paires à l'ouest. L'ordre d'arrivée alterne donc entre les zones.
COMMANDES = [
    Commande(id=101, poids_kg=300),
    Commande(id=102, poids_kg=400),
    Commande(id=103, poids_kg=300),
    Commande(id=104, poids_kg=200),
    Commande(id=105, poids_kg=350),
    Commande(id=106, poids_kg=250),
]
VEHICULES = [
    Vehicule(id=1, capacite_kg=1000, cout_km=4.0),
    Vehicule(id=2, capacite_kg=1000, cout_km=5.0),
]
DISTANCES = [
    [0, 5000, 5000, 7000, 7000, 7000, 7000],
    [5000, 0, 8000, 2000, 10000, 2000, 10000],
    [5000, 8000, 0, 10000, 2000, 10000, 2000],
    [7000, 2000, 10000, 0, 10000, 2000, 10000],
    [7000, 10000, 2000, 10000, 0, 10000, 2000],
    [7000, 2000, 10000, 2000, 10000, 0, 8000],
    [7000, 10000, 2000, 10000, 2000, 8000, 0],
]
# 40 km/h de moyenne, soit 90 s par km.
DUREES = [[metres * 90 // 1000 for metres in ligne] for ligne in DISTANCES]


def test_naif_remplit_les_camions_dans_l_ordre_d_arrivee():
    assert resoudre_naif(COMMANDES, VEHICULES, DISTANCES, DUREES) == [
        Tournee(
            type="NAIVE",
            vehicule_id=1,
            etapes=[Etape(1, 101, 450), Etape(2, 102, 1170), Etape(3, 103, 2070)],
            distance_m=30000,
            duree_s=2700,
            charge_kg=1000,
            cout=120.0,
        ),
        Tournee(
            type="NAIVE",
            vehicule_id=2,
            etapes=[Etape(1, 104, 630), Etape(2, 105, 1530), Etape(3, 106, 2250)],
            distance_m=32000,
            duree_s=2880,
            charge_kg=800,
            cout=160.0,
        ),
    ]


def test_naif_respecte_le_sens_des_trajets_et_arrondit_le_cout_au_centime():
    distances = [[0, 1000, 9000], [9000, 0, 2000], [4234, 9000, 0]]
    durees = [[0, 100, 900], [900, 0, 200], [400, 900, 0]]

    [tournee] = resoudre_naif(
        COMMANDES[:2], [Vehicule(1, 1000, 3.5)], distances, durees
    )

    assert (tournee.distance_m, tournee.duree_s, tournee.cout) == (7234, 700, 25.32)


def test_naif_place_une_commande_dans_le_premier_camion_ou_elle_tient():
    vehicules = [Vehicule(1, 350, 4.0), Vehicule(2, 1000, 5.0)]
    commandes = [Commande(101, 400), Commande(102, 300)]
    matrice = [[0] * 3 for _ in range(3)]

    tournees = resoudre_naif(commandes, vehicules, matrice, matrice)

    assert [(t.vehicule_id, t.etapes[0].commande_id) for t in tournees] == [
        (1, 102),
        (2, 101),
    ]


def test_naif_n_utilise_pas_de_camion_inutile():
    matrice = [[0, 1000], [1000, 0]]
    tournees = resoudre_naif(COMMANDES[:1], VEHICULES, matrice, matrice)
    assert [t.vehicule_id for t in tournees] == [1]


def test_naif_accepte_un_camion_plein_avec_des_poids_decimaux():
    # En flottants, 0.1 + 0.1 + 0.1 > 0.3.
    matrice = [[0] * 4 for _ in range(4)]
    commandes = [Commande(i, 0.1) for i in (1, 2, 3)]

    [tournee] = resoudre_naif(commandes, [Vehicule(1, 0.3, 4.0)], matrice, matrice)

    assert tournee.charge_kg == 0.3


def test_naif_sans_commande_ne_retourne_aucune_tournee():
    assert resoudre_naif([], VEHICULES, [[0]], [[0]]) == []


def test_naif_signale_la_commande_qui_ne_tient_dans_aucun_camion():
    with pytest.raises(ValueError, match="106"):
        resoudre_naif(
            COMMANDES, [Vehicule(1, 1000, 4.0), Vehicule(2, 600, 5.0)], DISTANCES, DUREES
        )


@pytest.mark.parametrize(
    ("distances", "durees"),
    [(DISTANCES[:6], DUREES), (DISTANCES, [ligne[:6] for ligne in DUREES])],
)
def test_naif_refuse_une_matrice_de_mauvaise_taille(distances, durees):
    with pytest.raises(ValueError, match="7x7"):
        resoudre_naif(COMMANDES, VEHICULES, distances, durees)
