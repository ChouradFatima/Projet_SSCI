import math

import pytest

from app.schemas import ProduitReappro
from app.services import reappro

URL = "/api/optimization/replenishment"


def _produit(**extra):
    base = dict(id_produit=1, demande_moyenne_jour=10, ecart_type_demande_jour=2, delai_reappro_jours=4,
                stock_actuel=30, cout_commande=100, cout_stockage_unitaire_annuel=2, niveau_service=0.95)
    return ProduitReappro(**{**base, **extra})


def test_stock_de_securite():
    # z(95 %) = 1.6449 ; SS = z x sigma x racine(L) = 1.6449 x 2 x 2
    assert reappro.stock_securite(_produit()) == pytest.approx(6.5795, abs=1e-3)


def test_seuil_de_reappro():
    # ROP = d x L + SS = 40 + 6.58
    assert reappro.seuil_reappro(_produit()) == pytest.approx(46.5795, abs=1e-3)


def test_quantite_economique():
    # EOQ = racine(2 x 3650 x 100 / 2)
    assert reappro.quantite_economique(_produit()) == pytest.approx(math.sqrt(365000), abs=1e-6)


def test_niveau_de_service_plus_haut_augmente_le_stock_de_securite():
    assert reappro.stock_securite(_produit(niveau_service=0.99)) > reappro.stock_securite(_produit(niveau_service=0.9))


def test_sans_variabilite_pas_de_stock_de_securite():
    assert reappro.stock_securite(_produit(ecart_type_demande_jour=0)) == 0


def test_a_commander_quand_sous_le_seuil():
    r = reappro.calculer(_produit(stock_actuel=30))
    assert r.a_commander is True and r.quantite_a_commander == r.quantite_economique == 605
    assert (r.stock_securite, r.seuil_reappro) == (7, 47)
    assert r.jours_avant_rupture == 3.0


def test_pas_de_commande_si_stock_suffisant_ou_deja_commande():
    assert reappro.calculer(_produit(stock_actuel=200)).a_commander is False
    assert reappro.calculer(_produit(stock_actuel=30, commande_en_cours=100)).a_commander is False


def test_demande_nulle():
    r = reappro.calculer(_produit(demande_moyenne_jour=0, ecart_type_demande_jour=0))
    assert r.quantite_economique == 0 and r.a_commander is False and r.jours_avant_rupture is None


def test_endpoint(client):
    corps = {"produits": [
        {"id_produit": 1, "id_entrepot": 1, "demande_moyenne_jour": 10, "ecart_type_demande_jour": 2,
         "delai_reappro_jours": 4, "stock_actuel": 30, "cout_commande": 100, "cout_stockage_unitaire_annuel": 2}]}
    r = client.post(URL, json=corps)
    assert r.status_code == 200
    res = r.json()["resultats"][0]
    assert res["seuil_reappro"] == 47 and res["quantite_economique"] == 605 and res["a_commander"] is True


def test_endpoint_validation(client):
    mauvais = {"id_produit": 1, "demande_moyenne_jour": -1, "delai_reappro_jours": 4,
               "cout_commande": 100, "cout_stockage_unitaire_annuel": 2}
    assert client.post(URL, json={"produits": [mauvais]}).status_code == 422
    assert client.post(URL, json={"produits": []}).status_code == 422
    assert client.post(URL, json={"produits": [{**mauvais, "demande_moyenne_jour": 5, "niveau_service": 1.5}]}).status_code == 422
