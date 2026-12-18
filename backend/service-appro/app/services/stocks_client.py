"""Client HTTP du service Stocks : entrée en stock à la réception d'une marchandise."""

import httpx

from app.config import settings


class StocksIndisponible(Exception):
    """Le service Stocks n'a pas pu enregistrer l'entrée."""


def entree_stock(id_produit: int, id_entrepot: int, quantite: int) -> None:
    """Enregistre une entrée de stock. Sans effet si STOCKS_ACTIVE=false."""
    if not settings.STOCKS_ACTIVE:
        return
    url = settings.STOCKS_URL.rstrip("/") + settings.STOCKS_ENTREE_PATH
    corps = {"id_produit": id_produit, "id_entrepot": id_entrepot, "quantite": quantite}
    try:
        rep = httpx.post(url, json=corps, timeout=settings.STOCKS_TIMEOUT_SECONDES)
    except httpx.HTTPError as exc:
        raise StocksIndisponible(f"Service Stocks injoignable : {exc}") from exc
    if rep.status_code >= 400:
        try:
            detail = rep.json().get("detail", rep.text)
        except ValueError:
            detail = rep.text
        raise StocksIndisponible(f"Service Stocks a refusé l'entrée (HTTP {rep.status_code}) : {detail}")
