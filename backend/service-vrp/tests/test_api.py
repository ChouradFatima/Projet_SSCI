"""Tests des routes API."""

from app.db.seed import donnees_demo


def _corps_demo():
    return donnees_demo().model_dump(mode="json")


def test_health(client):
    assert client.get("/health").json()["status"] == "ok"


def test_seed_cree_une_simulation_complete(client):
    r = client.post("/api/vrp/seed")
    assert r.status_code == 201
    data = r.json()
    assert data["statut"] == "TERMINEE"
    assert data["source_matrice"] == "HAVERSINE"
    assert data["initiale"]["tournees"] and data["optimisee"]["tournees"]
    assert data["optimisee"]["indicateurs"]["respect_capacites"] is True
    assert data["gain"]["gain_cout"] >= 0
    # Toutes les commandes sont servies dans la tournée optimisée
    servies = {e["id_commande"] for t in data["optimisee"]["tournees"] for e in t["etapes"]}
    assert servies == set(range(101, 113))


def test_contrat_api_optimization_routes(client):
    r = client.post("/api/optimization/routes", json=_corps_demo())
    assert r.status_code == 201
    assert r.json()["optimisee"]["indicateurs"]["nb_vehicules"] >= 1


def test_historique_detail_indicateurs_carte_feuille(client):
    id_sim = client.post("/api/vrp/seed").json()["id_simulation_vrp"]

    liste = client.get("/api/vrp/simulations").json()
    assert liste[0]["id_simulation_vrp"] == id_sim and liste[0]["nb_commandes"] == 12

    detail = client.get(f"/api/vrp/simulations/{id_sim}").json()
    assert detail["id_simulation_vrp"] == id_sim

    indic = client.get(f"/api/vrp/simulations/{id_sim}/indicateurs").json()
    assert indic["initiale"]["type_tournee"] == "INITIALE"
    assert indic["optimisee"]["type_tournee"] == "OPTIMISEE"

    carte = client.get(f"/api/vrp/simulations/{id_sim}/carte").json()
    assert carte["depot"]["type"] == "DEPOT"
    trace = carte["tournees"][0]["trace"]
    assert trace[0] == trace[-1]  # boucle dépôt -> dépôt

    id_tournee = detail["optimisee"]["tournees"][0]["id_tournee"]
    feuille = client.get(f"/api/vrp/tournees/{id_tournee}").json()
    assert [e["ordre_passage"] for e in feuille["etapes"]] == list(range(1, len(feuille["etapes"]) + 1))


def test_simulation_inconnue_404(client):
    assert client.get("/api/vrp/simulations/999").status_code == 404
    assert client.get("/api/vrp/tournees/999").status_code == 404
    assert client.delete("/api/vrp/simulations/999").status_code == 404


def test_suppression_en_cascade(client):
    id_sim = client.post("/api/vrp/seed").json()["id_simulation_vrp"]
    assert client.delete(f"/api/vrp/simulations/{id_sim}").status_code == 204
    assert client.get(f"/api/vrp/simulations/{id_sim}").status_code == 404
    assert client.get("/api/vrp/simulations").json() == []


def test_validation_entree_invalide(client):
    corps = _corps_demo()
    corps["commandes"][0]["latitude"] = 123  # hors limites
    assert client.post("/api/vrp/optimiser", json=corps).status_code == 422


def test_aucun_vehicule_disponible_422(client):
    corps = _corps_demo()
    for v in corps["vehicules"]:
        v["disponible"] = False
    r = client.post("/api/vrp/optimiser", json=corps)
    assert r.status_code == 422
    assert client.get("/api/vrp/simulations").json() == []  # rien n'a été enregistré


def test_commande_trop_lourde_rejetee(client):
    corps = _corps_demo()
    corps["commandes"][0]["poids_total"] = 5000
    data = client.post("/api/vrp/optimiser", json=corps).json()
    assert {"id_commande": 101, "raison": "POIDS_SUPERIEUR_CAPACITE_MAX"} in data["non_affectees"]
