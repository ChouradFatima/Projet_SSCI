"""Tests de la matrice de distances."""

import pytest

from app.config import settings
from app.services import distance_service
from app.services.distance_service import calculer_matrice, haversine_km, matrice_haversine

CASABLANCA = (33.5731, -7.5898)
RABAT = (34.0209, -6.8416)


def test_haversine_casablanca_rabat():
    assert haversine_km(*CASABLANCA, *RABAT) == pytest.approx(87, abs=5)


def test_haversine_meme_point():
    assert haversine_km(*CASABLANCA, *CASABLANCA) == 0


def test_matrice_symetrique_diagonale_nulle():
    pts = [CASABLANCA, RABAT, (33.6, -7.6)]
    dist, duree = matrice_haversine(pts, vitesse_kmh=40)
    for i in range(3):
        assert dist[i][i] == 0 and duree[i][i] == 0
        for j in range(3):
            assert dist[i][j] == dist[j][i]
    # Durée = distance / vitesse
    assert duree[0][1] == pytest.approx(dist[0][1] / 40 * 60, abs=0.01)


def test_repli_haversine_si_osrm_injoignable(monkeypatch):
    monkeypatch.setattr(settings, "OSRM_URL", "http://osrm.invalide:5000")

    def boom(*a, **k):
        raise ConnectionError("OSRM éteint")

    monkeypatch.setattr(distance_service.requests, "get", boom)
    _, _, source = calculer_matrice([CASABLANCA, RABAT])
    assert source == "HAVERSINE"


def test_sans_osrm_configure():
    _, _, source = calculer_matrice([CASABLANCA, RABAT])
    assert source == "HAVERSINE"
