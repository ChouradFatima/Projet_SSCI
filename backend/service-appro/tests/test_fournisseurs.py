from tests.conftest import FOURNISSEUR

URL = "/api/appro/fournisseurs"


def test_creer_et_lire(client):
    r = client.post(URL, json=FOURNISSEUR)
    assert r.status_code == 201
    f = r.json()
    assert f["statut"] == "ACTIF" and f["fiabilite"] == 92.5
    assert client.get(f"{URL}/{f['id_fournisseur']}").json()["nom"] == "Atlas Emballages"


def test_ice_doublon_409(client, fournisseur):
    assert client.post(URL, json=FOURNISSEUR).status_code == 409


def test_validation(client):
    assert client.post(URL, json={**FOURNISSEUR, "ice": "123"}).status_code == 422
    assert client.post(URL, json={**FOURNISSEUR, "fiabilite": 150}).status_code == 422
    assert client.post(URL, json={**FOURNISSEUR, "delai_livraison_jours": -1}).status_code == 422
    assert client.post(URL, json={**FOURNISSEUR, "email": "pas-un-email"}).status_code == 422
    assert client.post(URL, json={**FOURNISSEUR, "statut": "BIZARRE"}).status_code == 422


def test_liste_et_filtres(client):
    client.post(URL, json=FOURNISSEUR)
    client.post(URL, json={**FOURNISSEUR, "ice": "009999999000011", "nom": "Rif Palettes", "ville": "Tanger", "statut": "SUSPENDU"})
    assert len(client.get(URL).json()) == 2
    assert [f["nom"] for f in client.get(URL, params={"ville": "Tanger"}).json()] == ["Rif Palettes"]
    assert [f["nom"] for f in client.get(URL, params={"statut": "SUSPENDU"}).json()] == ["Rif Palettes"]
    assert [f["nom"] for f in client.get(URL, params={"q": "atlas"}).json()] == ["Atlas Emballages"]


def test_modification_partielle(client, fournisseur):
    id_f = fournisseur["id_fournisseur"]
    r = client.patch(f"{URL}/{id_f}", json={"statut": "SUSPENDU", "delai_livraison_jours": 9})
    assert r.status_code == 200
    f = r.json()
    assert f["statut"] == "SUSPENDU" and f["delai_livraison_jours"] == 9
    assert f["nom"] == "Atlas Emballages"  # inchangé
    assert client.patch(f"{URL}/{id_f}", json={"nom": None}).status_code == 422


def test_inconnu_404(client):
    assert client.get(f"{URL}/999").status_code == 404
    assert client.patch(f"{URL}/999", json={"nom": "x"}).status_code == 404
    assert client.delete(f"{URL}/999").status_code == 404


def test_suppression(client, fournisseur):
    id_f = fournisseur["id_fournisseur"]
    assert client.delete(f"{URL}/{id_f}").status_code == 204
    assert client.get(f"{URL}/{id_f}").status_code == 404


def test_suppression_refusee_si_historique(client, fournisseur):
    id_f = fournisseur["id_fournisseur"]
    client.post("/api/appro/contrats", json={
        "id_fournisseur": id_f, "reference": "CT-1", "objet": "Emballages",
        "date_debut": "2026-01-01", "date_fin": "2026-12-31"})
    assert client.delete(f"{URL}/{id_f}").status_code == 409
