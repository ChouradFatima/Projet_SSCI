"""Tests des solveurs (naïf et OR-Tools) et de la sauvegarde des tournées."""


from datetime import datetime

import pytest

from app.db import models
from app.services.naive_solver import (
    Commande,
    Etape,
    Tournee,
    Vehicule,
    resoudre_naif,
)
from app.services.ortools_solver import resoudre_ortools

from app.services.ortools_solver import resoudre_ortools
from app.services.persistence_service import sauvegarder_tournees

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


def optimiser(commandes, vehicules, distances, durees):
    # OR-Tools utilise tout le temps accordé : 1 s suffit pour ces petits cas.
    return resoudre_ortools(commandes, vehicules, distances, durees, time_limit_s=1)


def test_ortools_regroupe_les_commandes_par_zone_au_cout_minimal():
    tournees = optimiser(COMMANDES, VEHICULES, DISTANCES, DUREES)

    zones = {frozenset(e.commande_id for e in t.etapes) for t in tournees}
    assert zones == {frozenset({101, 103, 105}), frozenset({102, 104, 106})}
    assert [(t.type, t.vehicule_id, t.distance_m, t.duree_s, t.cout) for t in tournees] == [
        ("OPTIMISEE", 1, 16000, 1440, 64.0),
        ("OPTIMISEE", 2, 16000, 1440, 80.0),
    ]


def test_ortools_respecte_la_capacite_de_chaque_camion():
    # Le camion 2 est gratuit, mais trop petit pour deux commandes.
    vehicules = [Vehicule(1, 600, 4.0), Vehicule(2, 400.5, 0.0)]
    matrice = [[0 if i == j else 1000 for j in range(4)] for i in range(4)]
    commandes = [Commande(101, 300.5), Commande(102, 400.5), Commande(103, 299.5)]

    tournees = optimiser(commandes, vehicules, matrice, matrice)

    assert [(t.vehicule_id, t.charge_kg) for t in tournees] == [(1, 600), (2, 400.5)]


def test_ortools_choisit_le_camion_le_moins_cher_au_km():
    vehicules = [Vehicule(1, 1000, 5.25), Vehicule(2, 1000, 5.24)]
    matrice = [[0, 1000], [1000, 0]]

    [tournee] = optimiser(COMMANDES[:1], vehicules, matrice, matrice)

    assert (tournee.vehicule_id, tournee.cout) == (2, 10.48)


def test_ortools_respecte_le_sens_des_trajets():
    # 0 -> 2 -> 1 -> 0 coûte 3 km, le sens inverse 27 km.
    matrice = [[0, 9000, 1000], [1000, 0, 9000], [9000, 1000, 0]]

    [tournee] = optimiser(COMMANDES[:2], VEHICULES[:1], matrice, matrice)

    assert [e.commande_id for e in tournee.etapes] == [102, 101]
    assert tournee.distance_m == 3000


def test_ortools_sert_toutes_les_commandes_meme_si_la_flotte_est_pleine():
    # Seules répartitions possibles : 6+4 et 5+3+2.
    poids = [2, 3, 4, 5, 6]
    commandes = [Commande(i, p) for i, p in enumerate(poids, start=1)]
    vehicules = [Vehicule(1, 10, 4.0), Vehicule(2, 10, 4.0)]
    matrice = [[0 if i == j else 1000 for j in range(6)] for i in range(6)]

    tournees = optimiser(commandes, vehicules, matrice, matrice)

    assert sorted(e.commande_id for t in tournees for e in t.etapes) == [1, 2, 3, 4, 5]
    assert [t.charge_kg for t in tournees] == [10, 10]


def test_ortools_sans_commande_ne_retourne_aucune_tournee():
    assert optimiser([], VEHICULES, [[0]], [[0]]) == []


@pytest.mark.parametrize("vehicules", [[], [Vehicule(1, 1000, 4.0)]])
def test_ortools_signale_une_flotte_insuffisante(vehicules):
    with pytest.raises(ValueError, match="Aucune solution"):
        optimiser(COMMANDES, vehicules, DISTANCES, DUREES)


def test_ortools_refuse_une_matrice_de_mauvaise_taille():
    with pytest.raises(ValueError, match="7x7"):
        optimiser(COMMANDES, VEHICULES, DISTANCES[:6], DUREES)



DEPART = datetime(2026, 1, 5, 23, 50)


@pytest.fixture()
def simulation(db):
    simulation = models.SimulationVRP(id_entrepot=1)
    db.add(simulation)
    db.commit()
    return simulation


def tournee_calculee(type_tournee="NAIVE", vehicule_id=7):
    return Tournee(
        type=type_tournee,
        vehicule_id=vehicule_id,
        etapes=[Etape(1, 102, 90), Etape(2, 101, 900)],
        distance_m=7234,
        duree_s=1000,
        charge_kg=700.5,
        cout=25.32,
    )


def test_sauvegarde_convertit_la_tournee_aux_unites_de_la_base(db, simulation):
    sauvegarder_tournees(db, simulation.id_simulation_vrp, [tournee_calculee()], DEPART)
    db.commit()

    relue = db.query(models.Tournee).one()
    assert relue.id_simulation_vrp == simulation.id_simulation_vrp
    assert relue.type_tournee == "INITIALE"
    assert relue.id_vehicule == 7
    assert relue.heure_depart == DEPART
    assert float(relue.distance_totale) == 7.23
    assert relue.duree_totale_min == 17
    assert float(relue.charge_totale) == 700.5
    assert float(relue.cout_total) == 25.32


def test_sauvegarde_les_etapes_dans_l_ordre_avec_leur_heure_d_arrivee(db, simulation):
    sauvegarder_tournees(db, simulation.id_simulation_vrp, [tournee_calculee()], DEPART)
    db.commit()

    etapes = db.query(models.Tournee).one().etapes
    assert [(e.ordre_passage, e.id_commande, e.heure_arrivee) for e in etapes] == [
        (1, 102, datetime(2026, 1, 5, 23, 51, 30)),
        (2, 101, datetime(2026, 1, 6, 0, 5)),
    ]


def test_sauvegarde_retourne_les_tournees_avec_leur_id(db, simulation):
    naive, optimisee = sauvegarder_tournees(
        db,
        simulation.id_simulation_vrp,
        [tournee_calculee("NAIVE", 1), tournee_calculee("OPTIMISEE", 2)],
        DEPART,
    )

    assert db.get(models.Tournee, naive.id_tournee).type_tournee == "INITIALE"
    assert db.get(models.Tournee, optimisee.id_tournee).type_tournee == "OPTIMISEE"


def test_sauvegarde_laisse_l_appelant_valider_la_transaction(db, simulation):
    sauvegarder_tournees(db, simulation.id_simulation_vrp, [tournee_calculee()], DEPART)
    db.rollback()

    assert db.query(models.Tournee).count() == 0
    assert db.query(models.EtapeTournee).count() == 0

