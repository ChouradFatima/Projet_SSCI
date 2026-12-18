from datetime import date, timedelta

URL = "/api/appro/commandes-fournisseur"


def _corps(id_fournisseur, **extra):
    return {"id_fournisseur": id_fournisseur, "id_entrepot": 1, "id_responsable_achats": 7,
            "lignes": [{"id_produit": 10, "quantite_commandee": 100, "prix_unitaire": 12.5}], **extra}


def test_creation_brouillon_et_numero_automatique(client, fournisseur):
    r = client.post(URL, json=_corps(fournisseur["id_fournisseur"]))
    assert r.status_code == 201
    c = r.json()
    assert c["statut"] == "BROUILLON"
    assert c["numero"].startswith("CF-") and c["numero"].endswith(f"{c['id_commande_fournisseur']:05d}")
    assert c["montant_total"] == 1250.0
    assert c["lignes"][0]["quantite_recue"] == 0


def test_fournisseur_inactif_refuse(client, fournisseur):
    id_f = fournisseur["id_fournisseur"]
    client.patch(f"/api/appro/fournisseurs/{id_f}", json={"statut": "INACTIF"})
    assert client.post(URL, json=_corps(id_f)).status_code == 409


def test_validations(client, fournisseur):
    id_f = fournisseur["id_fournisseur"]
    assert client.post(URL, json=_corps(999)).status_code == 404
    assert client.post(URL, json={**_corps(id_f), "lignes": []}).status_code == 422
    assert client.post(URL, json={**_corps(id_f), "lignes": [{"id_produit": 1, "quantite_commandee": 0, "prix_unitaire": 1}]}).status_code == 422
    doublon = {"id_produit": 1, "quantite_commandee": 1, "prix_unitaire": 1}
    assert client.post(URL, json={**_corps(id_f), "lignes": [doublon, doublon]}).status_code == 422
    assert client.post(URL, json=_corps(id_f, date_commande="2026-05-10", date_livraison_prevue="2026-05-01")).status_code == 422


def test_numero_doublon_409(client, fournisseur):
    id_f = fournisseur["id_fournisseur"]
    assert client.post(URL, json=_corps(id_f, numero="CF-X")).status_code == 201
    assert client.post(URL, json=_corps(id_f, numero="CF-X")).status_code == 409


def test_liste_et_filtres(client, commande):
    assert len(client.get(URL).json()) == 1
    assert len(client.get(URL, params={"statut": "CONFIRMEE"}).json()) == 1
    assert client.get(URL, params={"statut": "LIVREE"}).json() == []


def test_transitions_statut(client, fournisseur):
    id_c = client.post(URL, json=_corps(fournisseur["id_fournisseur"])).json()["id_commande_fournisseur"]
    statut = lambda s: client.patch(f"{URL}/{id_c}/statut", json={"statut": s})
    assert statut("CONFIRMEE").status_code == 409  # il faut passer par ENVOYEE
    assert statut("ENVOYEE").status_code == 200
    assert statut("REFUSEE").status_code == 200
    assert statut("ENVOYEE").status_code == 409  # REFUSEE est terminal
    assert statut("LIVREE").status_code == 409  # LIVREE se pose par la réception


def test_reception_partielle_puis_totale(client, commande, appels_stock):
    id_c = commande["id_commande_fournisseur"]
    l1, l2 = commande["lignes"]

    r = client.post(f"{URL}/{id_c}/reception", json={"lignes": [{"id_ligne": l1["id_ligne"], "quantite_recue": 60}]})
    assert r.status_code == 200
    assert r.json()["statut"] == "CONFIRMEE"  # pas encore tout reçu
    assert appels_stock == [(10, 1, 60)]

    r = client.post(f"{URL}/{id_c}/reception", json={"lignes": [
        {"id_ligne": l1["id_ligne"], "quantite_recue": 40}, {"id_ligne": l2["id_ligne"], "quantite_recue": 50}]})
    assert r.status_code == 200
    assert r.json()["statut"] == "LIVREE"
    assert appels_stock == [(10, 1, 60), (10, 1, 40), (20, 1, 50)]
    assert [l["quantite_recue"] for l in r.json()["lignes"]] == [100, 50]


def test_reception_trop_grande_refusee_sans_appel_stock(client, commande, appels_stock):
    l1 = commande["lignes"][0]
    r = client.post(f"{URL}/{commande['id_commande_fournisseur']}/reception",
                    json={"lignes": [{"id_ligne": l1["id_ligne"], "quantite_recue": 101}]})
    assert r.status_code == 422
    assert appels_stock == []


def test_reception_ligne_inconnue_404(client, commande):
    r = client.post(f"{URL}/{commande['id_commande_fournisseur']}/reception",
                    json={"lignes": [{"id_ligne": 9999, "quantite_recue": 1}]})
    assert r.status_code == 404


def test_reception_refusee_si_statut_inadapte(client, fournisseur):
    cmd = client.post(URL, json=_corps(fournisseur["id_fournisseur"])).json()  # BROUILLON
    r = client.post(f"{URL}/{cmd['id_commande_fournisseur']}/reception",
                    json={"lignes": [{"id_ligne": cmd["lignes"][0]["id_ligne"], "quantite_recue": 1}]})
    assert r.status_code == 409


def test_stock_en_panne_ne_modifie_pas_la_commande(client, commande, monkeypatch):
    from app.services import stocks_client

    def en_panne(*a):
        raise stocks_client.StocksIndisponible("Service Stocks injoignable")

    monkeypatch.setattr(stocks_client, "entree_stock", en_panne)
    id_c = commande["id_commande_fournisseur"]
    l1 = commande["lignes"][0]
    r = client.post(f"{URL}/{id_c}/reception", json={"lignes": [{"id_ligne": l1["id_ligne"], "quantite_recue": 10}]})
    assert r.status_code == 502
    assert client.get(f"{URL}/{id_c}").json()["lignes"][0]["quantite_recue"] == 0


def test_stock_en_panne_en_cours_de_route_reste_coherent(client, commande, monkeypatch):
    """La 1re ligne passe, la 2e échoue : la 1re est bien enregistrée des deux côtés."""
    from app.services import stocks_client

    appels = []

    def une_seule_fois(p, e, q):
        if appels:
            raise stocks_client.StocksIndisponible("Service Stocks injoignable")
        appels.append((p, e, q))

    monkeypatch.setattr(stocks_client, "entree_stock", une_seule_fois)
    id_c = commande["id_commande_fournisseur"]
    l1, l2 = commande["lignes"]
    r = client.post(f"{URL}/{id_c}/reception", json={"lignes": [
        {"id_ligne": l1["id_ligne"], "quantite_recue": 100}, {"id_ligne": l2["id_ligne"], "quantite_recue": 50}]})
    assert r.status_code == 502
    assert r.json()["detail"]["lignes_deja_traitees"] == [l1["id_ligne"]]
    lignes = client.get(f"{URL}/{id_c}").json()["lignes"]
    assert [l["quantite_recue"] for l in lignes] == [100, 0]


def test_stocks_desactive_pas_d_appel_reseau(client, commande, monkeypatch):
    """Sans mock, avec STOCKS_ACTIVE=false : aucune requête HTTP n'est tentée."""
    import importlib

    from app.config import settings
    from app.services import stocks_client as module

    monkeypatch.setattr(settings, "STOCKS_ACTIVE", False)
    reel = importlib.reload(module)  # restaure la vraie fonction entree_stock
    try:
        assert reel.entree_stock(1, 1, 5) is None
    finally:
        importlib.reload(module)


def test_detection_des_retards(client, fournisseur):
    id_f = fournisseur["id_fournisseur"]
    hier = (date.today() - timedelta(days=1)).isoformat()
    id_c = client.post(URL, json=_corps(id_f, date_commande="2020-01-01", date_livraison_prevue=hier)).json()["id_commande_fournisseur"]
    for s in ("ENVOYEE", "CONFIRMEE"):
        client.patch(f"{URL}/{id_c}/statut", json={"statut": s})
    r = client.post(f"{URL}/retards/detecter").json()
    assert r == {"nb_commandes_en_retard": 1, "ids": [id_c]}
    assert client.get(f"{URL}/{id_c}").json()["statut"] == "EN_RETARD"


def test_suppression_seulement_brouillon(client, fournisseur, commande):
    assert client.delete(f"{URL}/{commande['id_commande_fournisseur']}").status_code == 409  # CONFIRMEE
    brouillon = client.post(URL, json=_corps(fournisseur["id_fournisseur"])).json()
    assert client.delete(f"{URL}/{brouillon['id_commande_fournisseur']}").status_code == 204
    assert client.get(f"{URL}/{brouillon['id_commande_fournisseur']}").status_code == 404
