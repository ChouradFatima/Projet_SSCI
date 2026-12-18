import os

# Évite toute connexion PostgreSQL lors de l'import de app.main
os.environ["DATABASE_URL"] = "sqlite:///:memory:"

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.base_de_donnees import Base, obtenir_db
from app.main import app
from app.services.client_stocks import ClientStocks, ErreurServiceStocks, obtenir_client_stocks

ID_EAU_MEDINA = 1
ID_JUS_ORANGE = 2


class FauxServiceStocks:
    """Double de service-stocks : mêmes règles métier (409 si stock insuffisant), en mémoire."""

    def __init__(self, stock_initial=None):
        self.quantite = dict(stock_initial or {ID_EAU_MEDINA: 1000, ID_JUS_ORANGE: 500})
        self.reserve = {id_produit: 0 for id_produit in self.quantite}
        self.appels = []
        self.indisponible = False

    def _verifier(self, id_produit):
        if self.indisponible:
            raise ErreurServiceStocks(503, {"code": "SERVICE_STOCKS_INDISPONIBLE"})
        if id_produit not in self.quantite:
            raise ErreurServiceStocks(409, {"code": "STOCK_INTROUVABLE", "id_produit": id_produit})

    def reserver(self, lignes):
        faites = []
        try:
            for id_produit, quantite in lignes:
                self._verifier(id_produit)
                if self.quantite[id_produit] - self.reserve[id_produit] < quantite:
                    raise ErreurServiceStocks(409, {"code": "STOCK_INSUFFISANT", "id_produit": id_produit})
                self.reserve[id_produit] += quantite
                faites.append((id_produit, quantite))
        except ErreurServiceStocks:
            for id_produit, quantite in faites:
                self.reserve[id_produit] -= quantite
            raise
        self.appels.append(("reserver", list(lignes)))

    def liberer(self, lignes):
        for id_produit, quantite in lignes:
            self._verifier(id_produit)
            self.reserve[id_produit] -= quantite
        self.appels.append(("liberer", list(lignes)))

    def sortir(self, lignes):
        for id_produit, quantite in lignes:
            self._verifier(id_produit)
            self.quantite[id_produit] -= quantite
            self.reserve[id_produit] -= quantite
        self.appels.append(("sortir", list(lignes)))


@pytest.fixture()
def stocks():
    return FauxServiceStocks()


@pytest.fixture()
def client_test(stocks):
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
    app.dependency_overrides[obtenir_client_stocks] = lambda: stocks
    try:
        with TestClient(app) as client:
            yield client
    finally:
        app.dependency_overrides.clear()
        Base.metadata.drop_all(bind=moteur_test)
        moteur_test.dispose()


# --- Utilitaires ---------------------------------------------------------------
def creer_client(client_test, nom="Restaurant Zitouna Fès", email="contact@zitouna-fes.ma"):
    reponse = client_test.post(
        "/api/clients",
        json={
            "nom": nom,
            "region": "Fès-Meknès",
            "adresse": "Médina de Fès",
            "segment": "Restaurant",
            "telephone": "+212535000000",
            "email": email,
            "id_commercial": 1,
        },
    )
    assert reponse.status_code == 201, reponse.text
    return reponse.json()["id_client"]


def creer_commande_demo(client_test, id_client, quantite=300):
    return client_test.post(
        "/api/orders",
        json={
            "id_client": id_client,
            "lignes": [{"id_produit": ID_EAU_MEDINA, "quantite": quantite, "prix_unitaire": "5.50"}],
            "id_utilisateur": 1,
        },
    )


def changer_statut(client_test, id_commande, statut):
    return client_test.patch(
        f"/api/orders/{id_commande}/statut",
        json={"nouveau_statut": statut, "id_utilisateur": 7},
    )


# --- Santé ---------------------------------------------------------------------
def test_sante(client_test: TestClient):
    reponse = client_test.get("/sante")
    assert reponse.status_code == 200
    assert reponse.json() == {"statut": "ok", "service": "service-commandes"}


# --- Scénario de démo Sprint Review ---------------------------------------------
def test_scenario_demo_zitouna_eau_medina(client_test: TestClient, stocks: FauxServiceStocks):
    """300 bouteilles d'eau Medina à 5,50 MAD pour le Restaurant Zitouna Fès = 1 650 MAD."""
    id_client = creer_client(client_test)

    reponse = creer_commande_demo(client_test, id_client)

    assert reponse.status_code == 201, reponse.text
    commande = reponse.json()
    assert commande["id_client"] == id_client
    assert commande["statut"] == "EN_ATTENTE"
    assert commande["montant_total"] == "1650.00"

    assert len(commande["lignes"]) == 1
    assert commande["lignes"][0]["id_produit"] == ID_EAU_MEDINA
    assert commande["lignes"][0]["quantite"] == 300
    assert commande["lignes"][0]["prix_unitaire"] == "5.50"

    assert len(commande["historiques"]) == 1
    assert commande["historiques"][0]["ancien_statut"] is None
    assert commande["historiques"][0]["nouveau_statut"] == "EN_ATTENTE"
    assert commande["historiques"][0]["id_utilisateur"] == 1

    # Réservation correspondante dans service-stocks
    assert stocks.appels == [("reserver", [(ID_EAU_MEDINA, 300)])]
    assert stocks.reserve[ID_EAU_MEDINA] == 300

    # La commande est visible via GET /api/orders et GET /api/orders/{id}
    assert [c["id_commande"] for c in client_test.get("/api/orders").json()] == [commande["id_commande"]]
    assert client_test.get(f"/api/orders/{commande['id_commande']}").json()["montant_total"] == "1650.00"


def test_creation_commande_stock_insuffisant_rien_cree(client_test: TestClient, stocks: FauxServiceStocks):
    id_client = creer_client(client_test)

    reponse = creer_commande_demo(client_test, id_client, quantite=5000)

    assert reponse.status_code == 409
    assert reponse.json()["detail"]["code"] == "STOCK_INSUFFISANT"
    assert client_test.get("/api/orders").json() == []
    assert stocks.reserve[ID_EAU_MEDINA] == 0


def test_creation_commande_service_stocks_indisponible(client_test: TestClient, stocks: FauxServiceStocks):
    id_client = creer_client(client_test)
    stocks.indisponible = True

    reponse = creer_commande_demo(client_test, id_client)

    assert reponse.status_code == 503
    assert reponse.json()["detail"]["code"] == "SERVICE_STOCKS_INDISPONIBLE"
    assert client_test.get("/api/orders").json() == []


def test_creation_commande_client_inexistant(client_test: TestClient, stocks: FauxServiceStocks):
    reponse = creer_commande_demo(client_test, id_client=999)
    assert reponse.status_code == 404
    assert stocks.appels == []


def test_creation_commande_sans_ligne_refusee(client_test: TestClient):
    id_client = creer_client(client_test)
    reponse = client_test.post("/api/orders", json={"id_client": id_client, "lignes": []})
    assert reponse.status_code == 422


# --- Clients : cas limites (anciennes erreurs 500) -----------------------------
def test_client_email_en_double_creation_et_modification(client_test: TestClient):
    creer_client(client_test, nom="A", email="a@exemple.ma")
    id_b = creer_client(client_test, nom="B", email="b@exemple.ma")

    reponse_creation = client_test.post("/api/clients", json={"nom": "C", "email": "a@exemple.ma"})
    assert reponse_creation.status_code == 409
    assert reponse_creation.json()["detail"] == "EMAIL_DEJA_UTILISE"

    reponse_modif = client_test.put(f"/api/clients/{id_b}", json={"email": "a@exemple.ma"})
    assert reponse_modif.status_code == 409

    # Garder son propre email reste autorisé
    assert client_test.put(f"/api/clients/{id_b}", json={"email": "b@exemple.ma", "nom": "B2"}).status_code == 200


def test_suppression_client_avec_commandes_refusee(client_test: TestClient):
    id_client = creer_client(client_test)
    assert creer_commande_demo(client_test, id_client).status_code == 201

    reponse = client_test.delete(f"/api/clients/{id_client}")

    assert reponse.status_code == 409
    assert reponse.json()["detail"] == "CLIENT_A_DES_COMMANDES"
    assert client_test.get(f"/api/clients/{id_client}").status_code == 200


def test_suppression_client_sans_commande(client_test: TestClient):
    id_client = creer_client(client_test)
    assert client_test.delete(f"/api/clients/{id_client}").status_code == 204
    assert client_test.get(f"/api/clients/{id_client}").status_code == 404
    assert client_test.delete(f"/api/clients/{id_client}").status_code == 404


# --- PUT / DELETE commande -------------------------------------------------------
def test_modification_commande_remplace_lignes_et_reservation(client_test: TestClient, stocks: FauxServiceStocks):
    id_client = creer_client(client_test)
    id_commande = creer_commande_demo(client_test, id_client).json()["id_commande"]

    reponse = client_test.put(
        f"/api/orders/{id_commande}",
        json={
            "lignes": [
                {"id_produit": ID_EAU_MEDINA, "quantite": 200, "prix_unitaire": "5.50"},
                {"id_produit": ID_JUS_ORANGE, "quantite": 10, "prix_unitaire": "12.00"},
            ]
        },
    )

    assert reponse.status_code == 200, reponse.text
    commande = reponse.json()
    assert commande["montant_total"] == "1220.00"  # 200 x 5,50 + 10 x 12,00
    assert len(commande["lignes"]) == 2
    assert stocks.reserve == {ID_EAU_MEDINA: 200, ID_JUS_ORANGE: 10}


def test_modification_commande_stock_insuffisant_restaure_reservation(
    client_test: TestClient, stocks: FauxServiceStocks
):
    id_client = creer_client(client_test)
    id_commande = creer_commande_demo(client_test, id_client).json()["id_commande"]

    reponse = client_test.put(
        f"/api/orders/{id_commande}",
        json={"lignes": [{"id_produit": ID_EAU_MEDINA, "quantite": 5000, "prix_unitaire": "5.50"}]},
    )

    assert reponse.status_code == 409
    assert stocks.reserve[ID_EAU_MEDINA] == 300
    assert client_test.get(f"/api/orders/{id_commande}").json()["montant_total"] == "1650.00"


def test_modification_commande_non_en_attente_refusee(client_test: TestClient):
    id_client = creer_client(client_test)
    id_commande = creer_commande_demo(client_test, id_client).json()["id_commande"]
    assert changer_statut(client_test, id_commande, "CONFIRMEE").status_code == 200

    reponse = client_test.put(f"/api/orders/{id_commande}", json={"id_client": id_client})

    assert reponse.status_code == 409
    assert reponse.json()["detail"]["code"] == "COMMANDE_NON_MODIFIABLE"


def test_modification_commande_client_inexistant(client_test: TestClient):
    id_client = creer_client(client_test)
    id_commande = creer_commande_demo(client_test, id_client).json()["id_commande"]
    assert client_test.put(f"/api/orders/{id_commande}", json={"id_client": 999}).status_code == 404


def test_suppression_commande_en_attente_libere_stock(client_test: TestClient, stocks: FauxServiceStocks):
    id_client = creer_client(client_test)
    id_commande = creer_commande_demo(client_test, id_client).json()["id_commande"]

    assert client_test.delete(f"/api/orders/{id_commande}").status_code == 204

    assert client_test.get(f"/api/orders/{id_commande}").status_code == 404
    assert stocks.reserve[ID_EAU_MEDINA] == 0
    # Le client n'a plus de commande : il peut maintenant être supprimé
    assert client_test.delete(f"/api/clients/{id_client}").status_code == 204


def test_suppression_commande_confirmee_refusee(client_test: TestClient):
    id_client = creer_client(client_test)
    id_commande = creer_commande_demo(client_test, id_client).json()["id_commande"]
    changer_statut(client_test, id_commande, "CONFIRMEE")

    reponse = client_test.delete(f"/api/orders/{id_commande}")

    assert reponse.status_code == 409
    assert reponse.json()["detail"]["code"] == "COMMANDE_NON_SUPPRIMABLE"


def test_commande_inexistante_404(client_test: TestClient):
    assert client_test.get("/api/orders/999").status_code == 404
    assert client_test.put("/api/orders/999", json={}).status_code == 404
    assert client_test.delete("/api/orders/999").status_code == 404
    assert changer_statut(client_test, 999, "CONFIRMEE").status_code == 404
    assert client_test.get("/api/orders/999/lignes").status_code == 404


# --- PATCH statut ---------------------------------------------------------------
def test_cycle_de_vie_complet_jusqu_a_livree(client_test: TestClient, stocks: FauxServiceStocks):
    id_client = creer_client(client_test)
    id_commande = creer_commande_demo(client_test, id_client).json()["id_commande"]

    for statut in ["CONFIRMEE", "EN_PREPARATION", "EXPEDIEE", "LIVREE"]:
        reponse = changer_statut(client_test, id_commande, statut)
        assert reponse.status_code == 200, reponse.text
        assert reponse.json()["statut"] == statut

    historiques = client_test.get(f"/api/orders/{id_commande}").json()["historiques"]
    assert [(h["ancien_statut"], h["nouveau_statut"]) for h in historiques] == [
        (None, "EN_ATTENTE"),
        ("EN_ATTENTE", "CONFIRMEE"),
        ("CONFIRMEE", "EN_PREPARATION"),
        ("EN_PREPARATION", "EXPEDIEE"),
        ("EXPEDIEE", "LIVREE"),
    ]
    assert historiques[-1]["id_utilisateur"] == 7

    # EXPEDIEE déclenche la sortie physique du stock réservé
    assert ("sortir", [(ID_EAU_MEDINA, 300)]) in stocks.appels
    assert stocks.quantite[ID_EAU_MEDINA] == 700
    assert stocks.reserve[ID_EAU_MEDINA] == 0


def test_transition_invalide_refusee(client_test: TestClient):
    id_client = creer_client(client_test)
    id_commande = creer_commande_demo(client_test, id_client).json()["id_commande"]

    reponse = changer_statut(client_test, id_commande, "LIVREE")

    assert reponse.status_code == 409
    assert reponse.json()["detail"] == {
        "code": "TRANSITION_INVALIDE",
        "statut_actuel": "EN_ATTENTE",
        "statut_demande": "LIVREE",
    }
    assert len(client_test.get(f"/api/orders/{id_commande}").json()["historiques"]) == 1


def test_statut_inconnu_refuse(client_test: TestClient):
    id_client = creer_client(client_test)
    id_commande = creer_commande_demo(client_test, id_client).json()["id_commande"]
    assert changer_statut(client_test, id_commande, "PERDUE").status_code == 422


def test_annulation_libere_stock_et_bloque_la_suite(client_test: TestClient, stocks: FauxServiceStocks):
    id_client = creer_client(client_test)
    id_commande = creer_commande_demo(client_test, id_client).json()["id_commande"]
    changer_statut(client_test, id_commande, "CONFIRMEE")

    reponse = changer_statut(client_test, id_commande, "ANNULEE")

    assert reponse.status_code == 200
    assert reponse.json()["statut"] == "ANNULEE"
    assert stocks.reserve[ID_EAU_MEDINA] == 0
    assert changer_statut(client_test, id_commande, "CONFIRMEE").status_code == 409
    # Une commande annulée peut être supprimée, sans nouvelle libération
    nb_appels = len(stocks.appels)
    assert client_test.delete(f"/api/orders/{id_commande}").status_code == 204
    assert len(stocks.appels) == nb_appels


def test_annulation_impossible_apres_expedition(client_test: TestClient):
    id_client = creer_client(client_test)
    id_commande = creer_commande_demo(client_test, id_client).json()["id_commande"]
    for statut in ["CONFIRMEE", "EN_PREPARATION", "EXPEDIEE"]:
        changer_statut(client_test, id_commande, statut)

    assert changer_statut(client_test, id_commande, "ANNULEE").status_code == 409


# --- CRUD lignes de commande ------------------------------------------------------
def test_crud_lignes_de_commande(client_test: TestClient, stocks: FauxServiceStocks):
    id_client = creer_client(client_test)
    id_commande = creer_commande_demo(client_test, id_client).json()["id_commande"]

    # Ajout
    reponse_ajout = client_test.post(
        f"/api/orders/{id_commande}/lignes",
        json={"id_produit": ID_JUS_ORANGE, "quantite": 20, "prix_unitaire": "12.00"},
    )
    assert reponse_ajout.status_code == 201, reponse_ajout.text
    assert reponse_ajout.json()["montant_total"] == "1890.00"  # 1650 + 20 x 12
    assert stocks.reserve[ID_JUS_ORANGE] == 20

    # Lecture
    lignes = client_test.get(f"/api/orders/{id_commande}/lignes").json()
    assert [(l["id_produit"], l["quantite"]) for l in lignes] == [(ID_EAU_MEDINA, 300), (ID_JUS_ORANGE, 20)]
    id_ligne_jus = lignes[1]["id_ligne"]
    id_ligne_eau = lignes[0]["id_ligne"]

    # Modification (quantité) : la réservation suit
    reponse_modif = client_test.put(f"/api/orders/{id_commande}/lignes/{id_ligne_jus}", json={"quantite": 5})
    assert reponse_modif.status_code == 200
    assert reponse_modif.json()["montant_total"] == "1710.00"  # 1650 + 5 x 12
    assert stocks.reserve[ID_JUS_ORANGE] == 5

    # Modification du prix seul : aucun appel à service-stocks
    nb_appels = len(stocks.appels)
    reponse_prix = client_test.put(
        f"/api/orders/{id_commande}/lignes/{id_ligne_jus}", json={"prix_unitaire": "10.00"}
    )
    assert reponse_prix.json()["montant_total"] == "1700.00"
    assert len(stocks.appels) == nb_appels

    # Suppression
    reponse_suppr = client_test.delete(f"/api/orders/{id_commande}/lignes/{id_ligne_jus}")
    assert reponse_suppr.status_code == 200
    assert reponse_suppr.json()["montant_total"] == "1650.00"
    assert stocks.reserve[ID_JUS_ORANGE] == 0

    # La dernière ligne ne peut pas être supprimée
    reponse_derniere = client_test.delete(f"/api/orders/{id_commande}/lignes/{id_ligne_eau}")
    assert reponse_derniere.status_code == 409
    assert reponse_derniere.json()["detail"]["code"] == "COMMANDE_SANS_LIGNE"


def test_lignes_cas_limites(client_test: TestClient, stocks: FauxServiceStocks):
    id_client = creer_client(client_test)
    id_commande = creer_commande_demo(client_test, id_client).json()["id_commande"]

    assert client_test.put(f"/api/orders/{id_commande}/lignes/999", json={"quantite": 1}).status_code == 404
    assert client_test.delete(f"/api/orders/{id_commande}/lignes/999").status_code == 404
    assert (
        client_test.post(
            f"/api/orders/{id_commande}/lignes",
            json={"id_produit": ID_JUS_ORANGE, "quantite": 0, "prix_unitaire": "1.00"},
        ).status_code
        == 422
    )
    # Stock insuffisant à l'ajout : la ligne n'est pas créée
    reponse = client_test.post(
        f"/api/orders/{id_commande}/lignes",
        json={"id_produit": ID_JUS_ORANGE, "quantite": 9999, "prix_unitaire": "1.00"},
    )
    assert reponse.status_code == 409
    assert len(client_test.get(f"/api/orders/{id_commande}/lignes").json()) == 1

    # Lignes figées une fois la commande confirmée
    changer_statut(client_test, id_commande, "CONFIRMEE")
    reponse_figee = client_test.post(
        f"/api/orders/{id_commande}/lignes",
        json={"id_produit": ID_JUS_ORANGE, "quantite": 1, "prix_unitaire": "1.00"},
    )
    assert reponse_figee.status_code == 409


# --- Client HTTP réel vers service-stocks (transport simulé) -----------------------
def test_client_stocks_traduit_les_reponses_http():
    appels = []

    def repondre(requete: httpx.Request) -> httpx.Response:
        import json

        corps = json.loads(requete.content)
        appels.append((requete.url.path, corps["id_produit"], corps["id_entrepot"], corps["quantite"]))
        if corps["id_produit"] == 404:
            return httpx.Response(404, json={"detail": "Stock introuvable"})
        if corps["id_produit"] == 409:
            return httpx.Response(409, json={"detail": "STOCK_INSUFFISANT"})
        return httpx.Response(200, json={})

    client = ClientStocks("http://stocks", id_entrepot=3, transport=httpx.MockTransport(repondre))

    client.reserver([(ID_EAU_MEDINA, 300)])
    assert appels == [("/api/stock/reserve", ID_EAU_MEDINA, 3, 300)]

    # Échec sur la 2e ligne : la 1re réservation est compensée (release)
    appels.clear()
    with pytest.raises(ErreurServiceStocks) as erreur:
        client.reserver([(ID_EAU_MEDINA, 10), (409, 1)])
    assert erreur.value.status_code == 409
    assert erreur.value.detail == {"code": "STOCK_INSUFFISANT", "id_produit": 409}
    assert appels[-1] == ("/api/stock/release", ID_EAU_MEDINA, 3, 10)

    with pytest.raises(ErreurServiceStocks) as erreur_404:
        client.reserver([(404, 1)])
    assert erreur_404.value.detail["code"] == "STOCK_INTROUVABLE"


def test_client_stocks_injoignable():
    def couper(requete: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("connexion refusée", request=requete)

    client = ClientStocks("http://stocks", id_entrepot=1, transport=httpx.MockTransport(couper))
    with pytest.raises(ErreurServiceStocks) as erreur:
        client.reserver([(ID_EAU_MEDINA, 1)])
    assert erreur.value.status_code == 503
