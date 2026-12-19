import os

# Base SQLite en mémoire, sans appel réel au service Stocks (avant l'import de l'application).
os.environ["DATABASE_URL"] = "sqlite://"
os.environ["DB_SCHEMA"] = ""
os.environ["STOCKS_ACTIVE"] = "true"

import pytest
from fastapi.testclient import TestClient

from app.database import Base, engine
from app.main import app
from app.services import stocks_client


@pytest.fixture()
def appels_stock(monkeypatch):
    """Remplace l'appel HTTP vers Stocks et mémorise les entrées demandées."""
    appels = []
    monkeypatch.setattr(stocks_client, "entree_stock", lambda p, e, q: appels.append((p, e, q)))
    return appels


@pytest.fixture()
def client(appels_stock):
    with TestClient(app) as c:  # le lifespan crée les tables
        yield c
    Base.metadata.drop_all(bind=engine)


FOURNISSEUR = {
    "ice": "001234567000089",
    "nom": "Atlas Emballages",
    "email": "contact@atlas-emballages.ma",
    "ville": "Casablanca",
    "region": "Casablanca-Settat",
    "delai_livraison_jours": 5,
    "fiabilite": 92.5,
}


@pytest.fixture()
def fournisseur(client):
    return client.post("/api/appro/fournisseurs", json=FOURNISSEUR).json()


@pytest.fixture()
def commande(client, fournisseur):
    """Commande de 2 lignes (100 + 50 unités) passée au statut CONFIRMEE."""
    r = client.post(
        "/api/appro/commandes-fournisseur",
        json={
            "id_fournisseur": fournisseur["id_fournisseur"],
            "id_entrepot": 1,
            "id_responsable_achats": 7,
            "lignes": [
                {"id_produit": 10, "quantite_commandee": 100, "prix_unitaire": 12.5},
                {"id_produit": 20, "quantite_commandee": 50, "prix_unitaire": 40},
            ],
        },
    )
    assert r.status_code == 201
    id_cmd = r.json()["id_commande_fournisseur"]
    for statut in ("ENVOYEE", "CONFIRMEE"):
        assert client.patch(f"/api/appro/commandes-fournisseur/{id_cmd}/statut", json={"statut": statut}).status_code == 200
    return client.get(f"/api/appro/commandes-fournisseur/{id_cmd}").json()
