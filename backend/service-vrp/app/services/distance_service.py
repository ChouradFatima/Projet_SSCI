"""Matrice distances/temps (OSRM + fallback Haversine)."""

import math

import requests

from app.config import settings

RAYON_TERRE_KM = 6371.0088
# Facteur de détour : une route est en moyenne ~30 % plus longue qu'à vol d'oiseau.
FACTEUR_DETOUR = 1.3


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = p2 - p1
    dlmb = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlmb / 2) ** 2
    return 2 * RAYON_TERRE_KM * math.asin(math.sqrt(a))


def matrice_haversine(points: list[tuple[float, float]], vitesse_kmh: float = 40.0):
    """Distances (km) et durées (min) approchées, symétriques, diagonale nulle."""
    n = len(points)
    distances = [[0.0] * n for _ in range(n)]
    durees = [[0.0] * n for _ in range(n)]
    for i in range(n):
        for j in range(n):
            if i != j:
                d = haversine_km(*points[i], *points[j]) * FACTEUR_DETOUR
                distances[i][j] = round(d, 3)
                durees[i][j] = round(d / vitesse_kmh * 60, 2)
    return distances, durees


def matrice_osrm(points: list[tuple[float, float]]):
    """Appelle l'API /table d'OSRM. Lève une exception en cas de problème."""
    coords = ";".join(f"{lon},{lat}" for lat, lon in points)
    url = f"{settings.OSRM_URL.rstrip('/')}/table/v1/driving/{coords}"
    rep = requests.get(url, params={"annotations": "distance,duration"}, timeout=settings.OSRM_TIMEOUT_S)
    rep.raise_for_status()
    data = rep.json()
    if data.get("code") != "Ok":
        raise RuntimeError(f"OSRM a répondu : {data.get('code')}")
    brut_d, brut_t = data["distances"], data["durations"]
    n = len(points)
    if any(v is None for ligne in brut_d for v in ligne) or any(v is None for ligne in brut_t for v in ligne):
        raise RuntimeError("OSRM : trajet impossible entre deux points")
    distances = [[round(brut_d[i][j] / 1000, 3) for j in range(n)] for i in range(n)]
    durees = [[round(brut_t[i][j] / 60, 2) for j in range(n)] for i in range(n)]
    return distances, durees


def calculer_matrice(points: list[tuple[float, float]], vitesse_kmh: float = 40.0):
    """Retourne (distances_km, durees_min, source). Essaie OSRM puis Haversine."""
    if settings.OSRM_URL:
        try:
            distances, durees = matrice_osrm(points)
            return distances, durees, "OSRM"
        except Exception:
            pass  # repli silencieux sur Haversine
    distances, durees = matrice_haversine(points, vitesse_kmh)
    return distances, durees, "HAVERSINE"
