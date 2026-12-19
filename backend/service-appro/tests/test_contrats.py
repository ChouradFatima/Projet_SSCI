from datetime import date, timedelta

URL = "/api/appro/contrats"


def _contrat(id_fournisseur, **extra):
    return {"id_fournisseur": id_fournisseur, "reference": "CT-2026-001", "objet": "Fourniture d'emballages",
            "date_debut": "2026-01-01", "date_fin": "2026-12-31", **extra}


def test_creer_contrat_valeurs_par_defaut(client, fournisseur):
    r = client.post(URL, json=_contrat(fournisseur["id_fournisseur"]))
    assert r.status_code == 201
    c = r.json()
    assert c["devise"] == "MAD" and c["delai_paiement_jours"] == 30


def test_fournisseur_inexistant_404(client):
    assert client.post(URL, json=_contrat(999)).status_code == 404


def test_reference_doublon_409(client, fournisseur):
    client.post(URL, json=_contrat(fournisseur["id_fournisseur"]))
    assert client.post(URL, json=_contrat(fournisseur["id_fournisseur"])).status_code == 409


def test_dates_incoherentes_422(client, fournisseur):
    r = client.post(URL, json=_contrat(fournisseur["id_fournisseur"], date_debut="2026-06-01", date_fin="2026-01-01"))
    assert r.status_code == 422


def test_modification_verifie_les_dates(client, fournisseur):
    c = client.post(URL, json=_contrat(fournisseur["id_fournisseur"])).json()
    assert client.patch(f"{URL}/{c['id_contrat']}", json={"date_fin": "2025-01-01"}).status_code == 422
    ok = client.patch(f"{URL}/{c['id_contrat']}", json={"delai_paiement_jours": 60})
    assert ok.status_code == 200 and ok.json()["delai_paiement_jours"] == 60


def test_filtres_fournisseur_et_en_cours(client, fournisseur):
    id_f = fournisseur["id_fournisseur"]
    hier, demain = date.today() - timedelta(days=1), date.today() + timedelta(days=1)
    client.post(URL, json=_contrat(id_f, reference="PASSE", date_debut="2020-01-01", date_fin="2020-12-31"))
    client.post(URL, json=_contrat(id_f, reference="ACTIF", date_debut=hier.isoformat(), date_fin=demain.isoformat()))
    assert len(client.get(URL, params={"id_fournisseur": id_f}).json()) == 2
    assert [c["reference"] for c in client.get(URL, params={"en_cours": True}).json()] == ["ACTIF"]


def test_suppression(client, fournisseur):
    c = client.post(URL, json=_contrat(fournisseur["id_fournisseur"])).json()
    assert client.delete(f"{URL}/{c['id_contrat']}").status_code == 204
    assert client.get(f"{URL}/{c['id_contrat']}").status_code == 404
