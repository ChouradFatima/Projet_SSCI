"""Tests des routes API."""

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.schemas.vrp_schemas import TourneeOut, TypeTournee
from app.services.indicators_service import calculer_gain_pct, calculer_indicateurs
from app.services.mock_data import store

BASE = "/api/vrp"


@pytest.fixture(autouse=True)
def etat_initial():
    """Chaque test repart de l'état initial (1 simulation de démonstration)."""
    store.reset()


@pytest.fixture
def client():
    return TestClient(app)


# --- santé -----------------------------------------------------------------
def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


# --- POST /optimiser ---------------------------------------------------------
def test_optimiser_cree_une_simulation(client):
    r = client.post(f"{BASE}/optimiser", json={"nom": "Test"})
    assert r.status_code == 201
    corps = r.json()
    assert corps["statut"] == "TERMINEE"
    assert corps["indicateurs"]["gain_km_pct"] >= 0
    assert client.get(f"{BASE}/simulations/{corps['id_simulation']}").status_code == 200


def test_optimiser_sans_corps(client):
    assert client.post(f"{BASE}/optimiser").status_code == 201


def test_optimiser_sous_ensemble_de_commandes(client):
    r = client.post(f"{BASE}/optimiser", json={"commande_ids": [1, 2, 3]})
    detail = client.get(f"{BASE}/simulations/{r.json()['id_simulation']}").json()
    assert detail["nb_commandes"] == 3


def test_optimiser_commandes_inconnues_renvoie_422(client):
    r = client.post(f"{BASE}/optimiser", json={"commande_ids": [999]})
    assert r.status_code == 422


def test_optimiser_parametre_invalide_renvoie_422(client):
    r = client.post(f"{BASE}/optimiser", json={"temps_limite_s": 0})
    assert r.status_code == 422


# --- GET /simulations --------------------------------------------------------
def test_historique(client):
    client.post(f"{BASE}/optimiser", json={"nom": "Deuxième"})
    r = client.get(f"{BASE}/simulations")
    assert r.status_code == 200
    ids = [s["id"] for s in r.json()]
    assert ids == sorted(ids, reverse=True)  # la plus récente d'abord
    assert len(ids) == 2


def test_detail_simulation(client):
    r = client.get(f"{BASE}/simulations/1")
    assert r.status_code == 200
    corps = r.json()
    assert corps["naive"] and corps["optimisee"]
    assert all(t["type_tournee"] == "NAIVE" for t in corps["naive"])
    assert all(t["type_tournee"] == "OPTIMISEE" for t in corps["optimisee"])


def test_detail_simulation_inconnue(client):
    assert client.get(f"{BASE}/simulations/999").status_code == 404


def test_toutes_les_commandes_sont_livrees_dans_les_deux_cas(client):
    corps = client.get(f"{BASE}/simulations/1").json()
    for cle in ("naive", "optimisee"):
        livrees = sorted(e["id_commande"] for t in corps[cle] for e in t["etapes"])
        assert livrees == sorted(set(livrees))  # pas de doublon
        assert len(livrees) == corps["nb_commandes"]


def test_capacite_respectee(client):
    corps = client.get(f"{BASE}/simulations/1").json()
    for t in corps["naive"] + corps["optimisee"]:
        assert t["charge_totale_kg"] <= t["vehicule"]["capacite_kg"]


# --- GET /indicateurs --------------------------------------------------------
def test_indicateurs(client):
    r = client.get(f"{BASE}/simulations/1/indicateurs")
    assert r.status_code == 200
    ind = r.json()
    assert ind["km_optimisee"] <= ind["km_naive"]
    assert ind["gain_km"] == pytest.approx(ind["km_naive"] - ind["km_optimisee"], abs=0.01)
    assert 0 <= ind["gain_km_pct"] <= 100


def test_indicateurs_simulation_inconnue(client):
    assert client.get(f"{BASE}/simulations/999/indicateurs").status_code == 404


# --- GET /carte --------------------------------------------------------------
def test_carte(client):
    r = client.get(f"{BASE}/simulations/1/carte")
    assert r.status_code == 200
    carte = r.json()
    assert {"lat", "lng"} <= carte["depot"].keys()
    for trace in carte["naive"] + carte["optimisee"]:
        assert trace["points"][0]["ordre"] == 0  # le dépôt d'abord
        # polyligne aller-retour : commence et finit au dépôt
        assert trace["trace"][0] == trace["trace"][-1]
        assert all(len(p) == 2 for p in trace["trace"])
        assert trace["couleur"].startswith("#")


def test_carte_simulation_inconnue(client):
    assert client.get(f"{BASE}/simulations/999/carte").status_code == 404


# --- GET /tournees/{id} ------------------------------------------------------
def test_feuille_de_route(client):
    id_tournee = client.get(f"{BASE}/simulations/1").json()["optimisee"][0]["id"]
    r = client.get(f"{BASE}/tournees/{id_tournee}")
    assert r.status_code == 200
    corps = r.json()
    assert corps["id"] == id_tournee
    assert corps["depot"]["lat"] is not None
    ordres = [e["ordre"] for e in corps["etapes"]]
    assert ordres == list(range(1, len(ordres) + 1))


def test_feuille_de_route_inconnue(client):
    assert client.get(f"{BASE}/tournees/999").status_code == 404


# --- POST /seed --------------------------------------------------------------
def test_seed_reinitialise_les_donnees(client):
    client.post(f"{BASE}/optimiser")
    r = client.post(f"{BASE}/seed")
    assert r.status_code == 200
    assert r.json()["nb_commandes"] > 0
    assert len(client.get(f"{BASE}/simulations").json()) == 1


def test_seed_interdit_en_production(client, monkeypatch):
    monkeypatch.setenv("APP_ENV", "production")
    assert client.post(f"{BASE}/seed").status_code == 403


# --- DELETE ------------------------------------------------------------------
def test_supprimer_simulation(client):
    assert client.delete(f"{BASE}/simulations/1").status_code == 200
    assert client.get(f"{BASE}/simulations/1").status_code == 404


def test_supprimer_simulation_inconnue(client):
    assert client.delete(f"{BASE}/simulations/999").status_code == 404


# --- indicateurs : tests unitaires des formules -----------------------------
def test_gain_pct():
    assert calculer_gain_pct(100, 75) == 25.0
    assert calculer_gain_pct(0, 0) == 0.0  # pas de division par zéro


def _tournee(km, cout):
    return TourneeOut(
        id=1,
        type_tournee=TypeTournee.NAIVE,
        distance_totale_km=km,
        duree_totale_min=0,
        cout_total=cout,
        charge_totale_kg=0,
    )


def test_calculer_indicateurs():
    ind = calculer_indicateurs(
        naive=[_tournee(100, 250), _tournee(50, 125)],
        optimisee=[_tournee(90, 225)],
    )
    assert ind.km_naive == 150 and ind.km_optimisee == 90
    assert ind.gain_km == 60 and ind.gain_km_pct == 40.0
    assert ind.gain_cout_pct == 40.0
    assert ind.nb_vehicules_naive == 2 and ind.nb_vehicules_optimisee == 1
