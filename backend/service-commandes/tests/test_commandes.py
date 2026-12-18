import os

# Évite toute connexion PostgreSQL lors de l'import de app.main
os.environ["DATABASE_URL"] = "sqlite:///:memory:"

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.base_de_donnees import Base, obtenir_db
from app.main import app


@pytest.fixture()
def client_test():
    """Fournit un TestClient FastAPI adossé à une base SQLite en mémoire isolée."""
    moteur_test = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SessionTest = sessionmaker(autocommit=False, autoflush=False, bind=moteur_test)
    Base.metadata.create_all(bind=moteur_test)

    def obtenir_db_test():
        db = SessionTest()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[obtenir_db] = obtenir_db_test
    try:
        with TestClient(app) as client:
            yield client
    finally:
        app.dependency_overrides.clear()
        Base.metadata.drop_all(bind=moteur_test)
        moteur_test.dispose()


def test_sante(client_test: TestClient):
    reponse = client_test.get("/sante")
    assert reponse.status_code == 200
    assert reponse.json() == {"statut": "ok", "service": "service-commandes"}


def test_scenario_demo_creation_commande(client_test: TestClient):
    # 1. Création d'un client via POST /api/clients
    reponse_client = client_test.post(
        "/api/clients",
        json={
            "nom": "Client Démo SmartSupply",
            "region": "Casablanca-Settat",
            "adresse": "123 Boulevard d'Anfa, Casablanca",
            "segment": "Entreprise",
            "telephone": "+212600000000",
            "email": "demo@smartsupply.ma",
            "id_commercial": 1,
        },
    )
    assert reponse_client.status_code == 201
    donnees_client = reponse_client.json()
    id_client = donnees_client["id_client"]

    # 2. Création d'une commande via POST /api/orders
    reponse_commande = client_test.post(
        "/api/orders",
        json={
            "id_client": id_client,
            "lignes": [
                {
                    "id_produit": 1,
                    "quantite": 300,
                    "prix_unitaire": 5.50,
                }
            ],
            "id_utilisateur": 1,
        },
    )

    # 3. Vérification de la réponse 201 Created
    assert reponse_commande.status_code == 201
    commande = reponse_commande.json()
    assert commande["id_client"] == id_client
    assert commande["statut"] == "EN_ATTENTE"
    assert commande["montant_total"] == "1650.00"

    assert len(commande["lignes"]) == 1
    assert commande["lignes"][0]["id_produit"] == 1
    assert commande["lignes"][0]["quantite"] == 300

    assert len(commande["historiques"]) == 1
    assert commande["historiques"][0]["ancien_statut"] is None
    assert commande["historiques"][0]["nouveau_statut"] == "EN_ATTENTE"
