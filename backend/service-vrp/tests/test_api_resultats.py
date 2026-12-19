"""Tests complémentaires de l'API : carte, indicateurs, historique, seed et validation."""

import pytest

from app.config import settings
from app.db.seed import donnees_demo


def _seed(client) -> dict:
    r = client.post("/api/vrp/seed")
    assert r.status_code == 201
    return r.json()


# --- carte (Leaflet) -------------------------------------------------------
def test_carte_structure_pour_leaflet(client):
    id_sim = _seed(client)["id_simulation_vrp"]
    carte = client.get(f"/api/vrp/simulations/{id_sim}/carte").json()

    depot = carte["depot"]
    assert depot["type"] == "DEPOT"
    assert -90 <= depot["latitude"] <= 90 and -180 <= depot["longitude"] <= 180

    types = {t["type_tournee"] for t in carte["tournees"]}
    assert types == {"INITIALE", "OPTIMISEE"}

    for t in carte["tournees"]:
        ordres = [p["ordre"] for p in t["points"]]
        assert ordres == list(range(1, len(ordres) + 1))
        # polyligne : dépôt + arrêts + retour au dépôt
        assert len(t["trace"]) == len(t["points"]) + 2
        assert t["trace"][0] == t["trace"][-1] == [depot["latitude"], depot["longitude"]]
        assert all(len(point) == 2 for point in t["trace"])


def test_carte_et_indicateurs_simulation_inconnue_404(client):
    assert client.get("/api/vrp/simulations/999/carte").status_code == 404
    assert client.get("/api/vrp/simulations/999/indicateurs").status_code == 404


# --- indicateurs -----------------------------------------------------------
def test_indicateurs_coherents_avec_les_gains(client):
    id_sim = _seed(client)["id_simulation_vrp"]
    ind = client.get(f"/api/vrp/simulations/{id_sim}/indicateurs").json()

    assert set(ind) == {"initiale", "optimisee", "gain"}
    assert set(ind["gain"]) == {
        "gain_distance_km",
        "gain_distance_pct",
        "gain_cout",
        "gain_cout_pct",
        "vehicules_economises",
    }
    attendu = ind["initiale"]["distance_totale"] - ind["optimisee"]["distance_totale"]
    assert ind["gain"]["gain_distance_km"] == pytest.approx(attendu, abs=0.011)
    assert ind["optimisee"]["respect_capacites"] is True


def test_optimisee_ne_livre_aucune_commande_deux_fois(client):
    data = _seed(client)
    ids = [e["id_commande"] for t in data["optimisee"]["tournees"] for e in t["etapes"]]
    assert len(ids) == len(set(ids))


# --- historique ------------------------------------------------------------
def test_historique_la_plus_recente_en_premier(client):
    premiere = _seed(client)["id_simulation_vrp"]
    seconde = _seed(client)["id_simulation_vrp"]

    liste = client.get("/api/vrp/simulations").json()
    assert [s["id_simulation_vrp"] for s in liste] == [seconde, premiere]
    assert all(s["nb_commandes"] == 12 for s in liste)


# --- seed ------------------------------------------------------------------
def test_seed_interdit_en_production(client, monkeypatch):
    monkeypatch.setattr(settings, "APP_ENV", "production")
    assert client.post("/api/vrp/seed").status_code == 403
    assert client.get("/api/vrp/simulations").json() == []  # rien n'a été créé


# --- validation de l'entrée ------------------------------------------------
@pytest.mark.parametrize("cle", ["commandes", "vehicules"])
def test_liste_vide_refusee(client, cle):
    corps = donnees_demo().model_dump(mode="json")
    corps[cle] = []
    assert client.post("/api/vrp/optimiser", json=corps).status_code == 422


def test_fenetre_horaire_incoherente_refusee(client):
    corps = donnees_demo().model_dump(mode="json")
    corps["commandes"][0]["debut_fenetre"] = "2026-12-19T14:00:00"
    corps["commandes"][0]["fin_fenetre"] = "2026-12-19T09:00:00"
    assert client.post("/api/vrp/optimiser", json=corps).status_code == 422
