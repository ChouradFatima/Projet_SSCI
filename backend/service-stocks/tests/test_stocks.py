import os

# Utilise une base SQLite en mémoire lors de l'import de app.main
os.environ["DATABASE_URL"] = "sqlite:///:memory:"

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app

TEST_DATABASE_URL = "sqlite:///:memory:"
engine_test = create_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine_test)


@pytest.fixture()
def client():
    """Fournit un TestClient avec une base SQLite nettoyée entre chaque test."""
    Base.metadata.drop_all(bind=engine_test)
    Base.metadata.create_all(bind=engine_test)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()
        Base.metadata.drop_all(bind=engine_test)


def test_health(client: TestClient):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "service-stocks"}


def test_workflow_complet_stock(client: TestClient):
    # 1. Création d'un produit et de deux entrepôts
    resp_produit = client.post(
        "/api/stock/produits",
        json={
            "reference": "PRD-001",
            "nom": "Produit Démo",
            "categorie": "Électronique",
            "prix": 120.5,
            "poids": 1.2,
            "volume": 0.05,
        },
    )
    assert resp_produit.status_code == 201
    id_produit = resp_produit.json()["id_produit"]

    resp_entrepot_1 = client.post(
        "/api/stock/entrepots",
        json={
            "nom_entrepot": "Entrepôt Casablanca",
            "localisation": "Casablanca",
            "capacite": 10000,
            "latitude": 33.5731,
            "longitude": -7.5898,
        },
    )
    assert resp_entrepot_1.status_code == 201
    id_entrepot_1 = resp_entrepot_1.json()["id_entrepot"]

    resp_entrepot_2 = client.post(
        "/api/stock/entrepots",
        json={
            "nom_entrepot": "Entrepôt Rabat",
            "localisation": "Rabat",
            "capacite": 5000,
            "latitude": 34.0209,
            "longitude": -6.8416,
        },
    )
    assert resp_entrepot_2.status_code == 201
    id_entrepot_2 = resp_entrepot_2.json()["id_entrepot"]

    # 2. Stock initial de 100 unités dans l'entrepôt 1
    resp_stock_init = client.post(
        "/api/stock",
        json={
            "id_produit": id_produit,
            "id_entrepot": id_entrepot_1,
            "quantite": 100,
            "quantite_reservee": 0,
            "stock_securite": 10,
            "seuil_reappro": 20,
        },
    )
    assert resp_stock_init.status_code == 201
    assert resp_stock_init.json()["quantite"] == 100
    assert resp_stock_init.json()["quantite_disponible"] == 100

    # 3. Réservation (Scénario 2) : 30 unités
    resp_reserve = client.post(
        "/api/stock/reserve",
        json={
            "id_produit": id_produit,
            "id_entrepot": id_entrepot_1,
            "quantite": 30,
        },
    )
    assert resp_reserve.status_code == 200
    data_reserve = resp_reserve.json()
    assert data_reserve["quantite"] == 100
    assert data_reserve["quantite_reservee"] == 30
    assert data_reserve["quantite_disponible"] == 70

    # 4. Réservation excessive : 80 unités -> 409 STOCK_INSUFFISANT
    resp_reserve_trop = client.post(
        "/api/stock/reserve",
        json={
            "id_produit": id_produit,
            "id_entrepot": id_entrepot_1,
            "quantite": 80,
        },
    )
    assert resp_reserve_trop.status_code == 409
    assert resp_reserve_trop.json()["detail"] == "STOCK_INSUFFISANT"

    # 5. Libération (Scénario 3) : 10 unités
    resp_release = client.post(
        "/api/stock/release",
        json={
            "id_produit": id_produit,
            "id_entrepot": id_entrepot_1,
            "quantite": 10,
        },
    )
    assert resp_release.status_code == 200
    data_release = resp_release.json()
    assert data_release["quantite_reservee"] == 20
    assert data_release["quantite_disponible"] == 80

    # 6. Entrée / Réception (Scénario 5) : 50 unités
    resp_in = client.post(
        "/api/stock/in",
        json={
            "id_produit": id_produit,
            "id_entrepot": id_entrepot_1,
            "quantite": 50,
        },
    )
    assert resp_in.status_code == 200
    assert resp_in.json()["quantite"] == 150

    # 7. Sortie / Expédition (Scénario 4) : 20 unités
    resp_out = client.post(
        "/api/stock/out",
        json={
            "id_produit": id_produit,
            "id_entrepot": id_entrepot_1,
            "quantite": 20,
        },
    )
    assert resp_out.status_code == 200
    data_out = resp_out.json()
    assert data_out["quantite"] == 130
    assert data_out["quantite_reservee"] == 0

    # 8. Transfert entre 2 entrepôts (Scénario 6) : 40 unités de 1 vers 2
    resp_transfer = client.post(
        "/api/stock/transfers",
        json={
            "id_produit": id_produit,
            "id_entrepot_source": id_entrepot_1,
            "id_entrepot_destination": id_entrepot_2,
            "quantite": 40,
        },
    )
    assert resp_transfer.status_code == 201
    assert resp_transfer.json()["statut"] == "EXECUTE"
    assert resp_transfer.json()["quantite"] == 40

    stock_e1 = client.get(
        "/api/stock",
        params={"id_produit": id_produit, "id_entrepot": id_entrepot_1},
    )
    assert stock_e1.status_code == 200
    assert stock_e1.json()[0]["quantite"] == 90

    stock_e2 = client.get(
        "/api/stock",
        params={"id_produit": id_produit, "id_entrepot": id_entrepot_2},
    )
    assert stock_e2.status_code == 200
    assert stock_e2.json()[0]["quantite"] == 40

    # 9. Ajustement inventaire (Scénario 7) : 95 unités sur entrepôt 1
    resp_adjust = client.post(
        "/api/stock/adjustments",
        json={
            "id_produit": id_produit,
            "id_entrepot": id_entrepot_1,
            "quantite_comptee": 95,
        },
    )
    assert resp_adjust.status_code == 200
    assert resp_adjust.json()["quantite"] == 95

    # 10. Historique des mouvements
    resp_mouvements = client.get("/api/stock/mouvements")
    assert resp_mouvements.status_code == 200
    types_mouvements = [m["type_mouvement"] for m in resp_mouvements.json()]
    assert {
        "RESERVATION",
        "LIBERATION",
        "ENTREE",
        "SORTIE",
        "TRANSFERT",
        "AJUSTEMENT",
    }.issubset(set(types_mouvements))
    assert types_mouvements.count("TRANSFERT") == 2


# --- Scénario de démo Sprint Review ---------------------------------------------
def _creer_medina_et_entrepot_fes(client: TestClient, quantite_initiale: int = 1000):
    resp_produit = client.post(
        "/api/stock/produits",
        json={
            "reference": "EAU-MEDINA-1.5L",
            "nom": "Eau minérale Medina 1,5 L",
            "categorie": "Boissons",
            "prix": 5.50,
            "poids": 1.5,
            "volume": 0.0015,
        },
    )
    assert resp_produit.status_code == 201
    id_produit = resp_produit.json()["id_produit"]

    resp_entrepot = client.post(
        "/api/stock/entrepots",
        json={
            "nom_entrepot": "Entrepôt Fès",
            "localisation": "Fès",
            "capacite": 20000,
            "latitude": 34.0331,
            "longitude": -5.0003,
        },
    )
    assert resp_entrepot.status_code == 201
    id_entrepot = resp_entrepot.json()["id_entrepot"]

    resp_stock = client.post(
        "/api/stock",
        json={"id_produit": id_produit, "id_entrepot": id_entrepot, "quantite": quantite_initiale},
    )
    assert resp_stock.status_code == 201
    return id_produit, id_entrepot


def test_scenario_demo_reservation_300_eau_medina(client: TestClient):
    """Commande Restaurant Zitouna Fès : réservation de 300 bouteilles d'eau Medina."""
    id_produit, id_entrepot = _creer_medina_et_entrepot_fes(client, quantite_initiale=1000)
    requete = {"id_produit": id_produit, "id_entrepot": id_entrepot, "quantite": 300}

    resp_reserve = client.post("/api/stock/reserve", json=requete)
    assert resp_reserve.status_code == 200
    stock = resp_reserve.json()
    assert stock["quantite"] == 1000
    assert stock["quantite_reservee"] == 300
    assert stock["quantite_disponible"] == 700

    mouvements = client.get("/api/stock/mouvements", params={"id_stock": stock["id_stock"]}).json()
    assert [(m["type_mouvement"], m["quantite"]) for m in mouvements] == [("RESERVATION", 300)]

    # Annulation de la commande -> libération
    resp_release = client.post("/api/stock/release", json=requete)
    assert resp_release.status_code == 200
    assert resp_release.json()["quantite_reservee"] == 0
    assert resp_release.json()["quantite_disponible"] == 1000


def test_reservation_300_stock_insuffisant(client: TestClient):
    id_produit, id_entrepot = _creer_medina_et_entrepot_fes(client, quantite_initiale=250)
    resp = client.post(
        "/api/stock/reserve",
        json={"id_produit": id_produit, "id_entrepot": id_entrepot, "quantite": 300},
    )
    assert resp.status_code == 409
    assert resp.json()["detail"] == "STOCK_INSUFFISANT"


# --- Cas limites --------------------------------------------------------------------
def test_cas_limites_stocks(client: TestClient):
    id_produit, id_entrepot = _creer_medina_et_entrepot_fes(client, quantite_initiale=100)
    base = {"id_produit": id_produit, "id_entrepot": id_entrepot}

    # Stock inexistant pour ce couple produit / entrepôt
    resp_404 = client.post("/api/stock/reserve", json={"id_produit": 999, "id_entrepot": id_entrepot, "quantite": 1})
    assert resp_404.status_code == 404

    # Quantité nulle ou négative
    assert client.post("/api/stock/reserve", json={**base, "quantite": 0}).status_code == 422
    assert client.post("/api/stock/release", json={**base, "quantite": -5}).status_code == 422

    # Libérer plus que réservé
    resp_release = client.post("/api/stock/release", json={**base, "quantite": 1})
    assert resp_release.status_code == 409
    assert resp_release.json()["detail"] == "RESERVATION_INSUFFISANTE"

    # Sortie sans réservation préalable
    resp_out = client.post("/api/stock/out", json={**base, "quantite": 1})
    assert resp_out.status_code == 409
    assert resp_out.json()["detail"] == "STOCK_INCOHERENT"

    # Ajustement sous le niveau réservé
    client.post("/api/stock/reserve", json={**base, "quantite": 40})
    resp_ajust = client.post("/api/stock/adjustments", json={**base, "quantite_comptee": 30})
    assert resp_ajust.status_code == 409
    assert resp_ajust.json()["detail"] == "QUANTITE_INFERIEURE_AUX_RESERVATIONS"

    # Transfert vers le même entrepôt / plus que le disponible
    transfert = {"id_produit": id_produit, "id_entrepot_source": id_entrepot, "quantite": 10}
    assert client.post("/api/stock/transfers", json={**transfert, "id_entrepot_destination": id_entrepot}).status_code == 400
    resp_transfert = client.post(
        "/api/stock/transfers",
        json={**transfert, "id_entrepot_destination": 999, "quantite": 61},
    )
    assert resp_transfert.status_code == 409  # disponible = 100 - 40 = 60
    assert (
        client.post("/api/stock/transfers", json={**transfert, "id_entrepot_destination": 999}).status_code
        == 404
    )


def test_doublons_et_incoherences_a_la_creation(client: TestClient):
    id_produit, id_entrepot = _creer_medina_et_entrepot_fes(client)

    resp_doublon_produit = client.post(
        "/api/stock/produits",
        json={"reference": "EAU-MEDINA-1.5L", "nom": "X", "categorie": "Y", "prix": 1, "poids": 1, "volume": 1},
    )
    assert resp_doublon_produit.status_code == 409

    resp_doublon_stock = client.post("/api/stock", json={"id_produit": id_produit, "id_entrepot": id_entrepot})
    assert resp_doublon_stock.status_code == 409

    resp_produit_inconnu = client.post("/api/stock", json={"id_produit": 999, "id_entrepot": id_entrepot})
    assert resp_produit_inconnu.status_code == 404

    resp_e2 = client.post(
        "/api/stock/entrepots",
        json={"nom_entrepot": "Meknès", "localisation": "Meknès", "capacite": 100, "latitude": 33.9, "longitude": -5.5},
    )
    resp_incoherent = client.post(
        "/api/stock",
        json={
            "id_produit": id_produit,
            "id_entrepot": resp_e2.json()["id_entrepot"],
            "quantite": 5,
            "quantite_reservee": 10,
        },
    )
    assert resp_incoherent.status_code == 409
    assert resp_incoherent.json()["detail"] == "STOCK_INCOHERENT"
