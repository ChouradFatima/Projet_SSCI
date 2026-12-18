"""Client HTTP vers service-stocks.

service-commandes ne référence les produits que par `id_produit` : chaque ligne de commande
est réservée dans l'entrepôt configuré par `STOCKS_ID_ENTREPOT`.
"""
import logging
from typing import Callable, List, Optional, Sequence, Tuple

import httpx

from app.core.config import parametres

journal = logging.getLogger(__name__)

# (id_produit, quantite)
LigneStock = Tuple[int, int]


class ErreurServiceStocks(Exception):
    """Erreur renvoyée au client HTTP avec le code et le détail indiqués."""

    def __init__(self, status_code: int, detail: dict):
        super().__init__(detail)
        self.status_code = status_code
        self.detail = detail


class ClientStocks:
    """Appels synchrones vers l'API REST de service-stocks."""

    def __init__(
        self,
        url_base: str,
        id_entrepot: int,
        timeout: float = 5.0,
        transport: Optional[httpx.BaseTransport] = None,
    ):
        self.url_base = url_base.rstrip("/")
        self.id_entrepot = id_entrepot
        self.timeout = timeout
        self.transport = transport

    # --- API publique -------------------------------------------------
    def reserver(self, lignes: Sequence[LigneStock]) -> None:
        self._executer_lot("/api/stock/reserve", lignes, compensation="/api/stock/release")

    def liberer(self, lignes: Sequence[LigneStock]) -> None:
        self._executer_lot("/api/stock/release", lignes, compensation="/api/stock/reserve")

    def sortir(self, lignes: Sequence[LigneStock]) -> None:
        # Pas d'opération inverse simple pour une sortie physique : aucune compensation.
        self._executer_lot("/api/stock/out", lignes, compensation=None)

    # --- Interne --------------------------------------------------------
    def _executer_lot(self, chemin: str, lignes: Sequence[LigneStock], compensation: Optional[str]) -> None:
        deja_faites: List[LigneStock] = []
        with httpx.Client(base_url=self.url_base, timeout=self.timeout, transport=self.transport) as http:
            try:
                for ligne in lignes:
                    self._appeler(http, chemin, ligne)
                    deja_faites.append(ligne)
            except ErreurServiceStocks:
                if compensation:
                    for ligne in reversed(deja_faites):
                        try:
                            self._appeler(http, compensation, ligne)
                        except ErreurServiceStocks:
                            journal.error("Compensation %s impossible pour %s", compensation, ligne)
                raise

    def _appeler(self, http: httpx.Client, chemin: str, ligne: LigneStock) -> None:
        id_produit, quantite = ligne
        try:
            reponse = http.post(
                chemin,
                json={"id_produit": id_produit, "id_entrepot": self.id_entrepot, "quantite": quantite},
            )
        except httpx.RequestError as exc:
            journal.error("service-stocks injoignable (%s) : %s", chemin, exc)
            raise ErreurServiceStocks(503, {"code": "SERVICE_STOCKS_INDISPONIBLE"}) from exc

        if reponse.status_code == 200:
            return
        if reponse.status_code == 404:
            raise ErreurServiceStocks(
                409,
                {"code": "STOCK_INTROUVABLE", "id_produit": id_produit, "id_entrepot": self.id_entrepot},
            )
        if reponse.status_code == 409:
            try:
                code = reponse.json().get("detail", "CONFLIT_STOCK")
            except ValueError:
                code = "CONFLIT_STOCK"
            raise ErreurServiceStocks(409, {"code": code, "id_produit": id_produit})
        raise ErreurServiceStocks(
            502,
            {"code": "ERREUR_SERVICE_STOCKS", "statut_http": reponse.status_code, "id_produit": id_produit},
        )


class ClientStocksDesactive:
    """Utilisé quand STOCKS_ACTIVE=false : aucune réservation n'est faite."""

    def reserver(self, lignes: Sequence[LigneStock]) -> None:
        return None

    def liberer(self, lignes: Sequence[LigneStock]) -> None:
        return None

    def sortir(self, lignes: Sequence[LigneStock]) -> None:
        return None


def obtenir_client_stocks():
    """Dépendance FastAPI (surchargée dans les tests)."""
    if not parametres.STOCKS_ACTIVE:
        return ClientStocksDesactive()
    return ClientStocks(
        url_base=parametres.STOCKS_URL,
        id_entrepot=parametres.STOCKS_ID_ENTREPOT,
        timeout=parametres.STOCKS_TIMEOUT_SECONDES,
    )


def compenser_sans_echec(action: Callable[[], None], description: str) -> None:
    """Exécute une compensation sans masquer l'erreur d'origine si elle échoue."""
    try:
        action()
    except ErreurServiceStocks:
        journal.error("Compensation impossible : %s", description)
