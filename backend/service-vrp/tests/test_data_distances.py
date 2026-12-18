"""Tests de la matrice de distances."""

import pytest

from app.config import settings
from app.services import distance_service
from app.services.distance_service import calculer_matrice, haversine_km, matrice_haversine

CASABLANCA = (33.5731, -7.5898)
RABAT = (34.0209, -6.8416)


def test_haversine_casablanca_rabat():
    assert haversine_km(*CASABLANCA, *RABAT) == pytest.approx(87, abs=5)


def test_haversine_meme_point():
    assert haversine_km(*CASABLANCA, *CASABLANCA) == 0


def test_matrice_symetrique_diagonale_nulle():
    pts = [CASABLANCA, RABAT, (33.6, -7.6)]
    dist, duree = matrice_haversine(pts, vitesse_kmh=40)
    for i in range(3):
        assert dist[i][i] == 0 and duree[i][i] == 0
        for j in range(3):
            assert dist[i][j] == dist[j][i]
    # Durée = distance / vitesse
    assert duree[0][1] == pytest.approx(dist[0][1] / 40 * 60, abs=0.01)


def test_repli_haversine_si_osrm_injoignable(monkeypatch):
    monkeypatch.setattr(settings, "OSRM_URL", "http://osrm.invalide:5000")

    def boom(*a, **k):
        raise ConnectionError("OSRM éteint")

    monkeypatch.setattr(distance_service.requests, "get", boom)
    _, _, source = calculer_matrice([CASABLANCA, RABAT])
    assert source == "HAVERSINE"


def test_sans_osrm_configure():
    _, _, source = calculer_matrice([CASABLANCA, RABAT])
    assert source == "HAVERSINE"


# ----------------------------- Tables, données de test, sélection -----------------------------
from datetime import datetime

from sqlalchemy import inspect

from app.db.models import EtapeTournee, Indicateurs, SimulationVRP, Tournee
from app.db.seed import donnees_demo
from app.services.selection_service import selectionner


def test_les_tables_du_mld_sont_creees(db):
    tables = set(inspect(db.get_bind()).get_table_names())
    assert {"simulation_vrp", "simulation_commande", "matrice_distance_temps",
            "indicateurs", "tournee", "etape_tournee"} <= tables


def test_enregistrer_une_simulation_avec_tournee_etape_indicateurs(db):
    sim = SimulationVRP(id_entrepot=1, statut="TERMINEE")
    tournee = Tournee(type_tournee="INITIALE", id_vehicule=1, distance_totale=12.5)
    tournee.etapes.append(EtapeTournee(ordre_passage=1, id_commande=101, heure_arrivee=datetime(2026, 1, 1, 9)))
    sim.tournees.append(tournee)
    sim.indicateurs.append(Indicateurs(type_tournee="INITIALE", distance_totale=12.5, nb_vehicules=1))
    db.add(sim)
    db.commit()

    relu = db.get(SimulationVRP, sim.id_simulation_vrp)
    assert relu.tournees[0].etapes[0].id_commande == 101
    assert relu.indicateurs[0].nb_vehicules == 1


def test_supprimer_une_simulation_supprime_ses_tournees(db):
    sim = SimulationVRP(id_entrepot=1)
    sim.tournees.append(Tournee(type_tournee="OPTIMISEE", id_vehicule=1))
    db.add(sim)
    db.commit()
    db.delete(sim)
    db.commit()
    assert db.query(Tournee).count() == 0


def test_donnees_de_test_depot_commandes_vehicules():
    req = donnees_demo()
    assert req.depot.id_entrepot == 1
    assert len(req.commandes) == 12 and len(req.vehicules) == 4
    assert any(c.urgente for c in req.commandes)
    assert any(c.debut_fenetre for c in req.commandes)


def test_selection_garde_les_vehicules_disponibles_et_les_commandes_transportables():
    req = donnees_demo()
    req.vehicules[0].disponible = False
    req.commandes[0].poids_total = 9999  # plus lourd que le plus gros véhicule
    sel = selectionner(req)
    assert [v.id_vehicule for v in sel.vehicules] == [2, 3, 4]
    assert [r["id_commande"] for r in sel.rejetees] == [req.commandes[0].id_commande]
    assert len(sel.commandes) == 11


def test_selection_ignore_les_doublons():
    req = donnees_demo()
    req.commandes.append(req.commandes[0])
    assert len(selectionner(req).commandes) == 12


def test_selection_sans_vehicule_disponible():
    req = donnees_demo()
    for v in req.vehicules:
        v.disponible = False
    with pytest.raises(ValueError):
        selectionner(req)
