from typing import List
from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.core.base_de_donnees import obtenir_db
from app.schemas.commande_client import (
    ChangementStatut,
    CommandeCreation,
    CommandeModification,
    CommandeReponse,
)
from app.schemas.ligne_commande import (
    LigneCommandeCreation,
    LigneCommandeModification,
    LigneCommandeReponse,
)
from app.services import service_client, service_commande
from app.services.client_stocks import obtenir_client_stocks

router = APIRouter(prefix="/api/orders", tags=["Commandes"])

REPONSES_METIER = {
    404: {"description": "Commande, ligne ou client introuvable"},
    409: {"description": "Conflit métier (statut, transition, stock insuffisant...)"},
    503: {"description": "service-stocks injoignable (SERVICE_STOCKS_INDISPONIBLE)"},
}


# --- Commandes -----------------------------------------------------------------
@router.get("", response_model=List[CommandeReponse])
def lister_commandes(db: Session = Depends(obtenir_db)):
    return service_commande.lister_commandes(db)


@router.get("/{id_commande}", response_model=CommandeReponse)
def obtenir_commande(id_commande: int, db: Session = Depends(obtenir_db)):
    commande = service_commande.obtenir_commande(db, id_commande)
    if not commande:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Commande introuvable")
    return commande


@router.post("", response_model=CommandeReponse, status_code=status.HTTP_201_CREATED, responses=REPONSES_METIER)
def creer_commande(
    donnees: CommandeCreation,
    db: Session = Depends(obtenir_db),
    stocks=Depends(obtenir_client_stocks),
):
    """Crée la commande au statut EN_ATTENTE et réserve le stock dans service-stocks."""
    client = service_client.obtenir_client(db, donnees.id_client)
    if not client:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Client introuvable")
    return service_commande.creer_commande(db, donnees, stocks)


@router.put("/{id_commande}", response_model=CommandeReponse, responses=REPONSES_METIER)
def modifier_commande(
    id_commande: int,
    donnees: CommandeModification,
    db: Session = Depends(obtenir_db),
    stocks=Depends(obtenir_client_stocks),
):
    """Modifie une commande EN_ATTENTE (client et/ou remplacement complet des lignes)."""
    return service_commande.modifier_commande(db, id_commande, donnees, stocks)


@router.delete("/{id_commande}", status_code=status.HTTP_204_NO_CONTENT, responses=REPONSES_METIER)
def supprimer_commande(
    id_commande: int,
    db: Session = Depends(obtenir_db),
    stocks=Depends(obtenir_client_stocks),
):
    """Supprime une commande EN_ATTENTE (stock libéré) ou ANNULEE."""
    service_commande.supprimer_commande(db, id_commande, stocks)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.patch("/{id_commande}/statut", response_model=CommandeReponse, responses=REPONSES_METIER)
def changer_statut(
    id_commande: int,
    donnees: ChangementStatut,
    db: Session = Depends(obtenir_db),
    stocks=Depends(obtenir_client_stocks),
):
    """Fait évoluer le statut (avec historique). ANNULEE libère le stock, EXPEDIEE le sort."""
    return service_commande.changer_statut(db, id_commande, donnees, stocks)


# --- Lignes de commande --------------------------------------------------------
@router.get("/{id_commande}/lignes", response_model=List[LigneCommandeReponse])
def lister_lignes(id_commande: int, db: Session = Depends(obtenir_db)):
    return service_commande.lister_lignes(db, id_commande)


@router.post(
    "/{id_commande}/lignes",
    response_model=CommandeReponse,
    status_code=status.HTTP_201_CREATED,
    responses=REPONSES_METIER,
)
def ajouter_ligne(
    id_commande: int,
    donnees: LigneCommandeCreation,
    db: Session = Depends(obtenir_db),
    stocks=Depends(obtenir_client_stocks),
):
    """Ajoute une ligne à une commande EN_ATTENTE et renvoie la commande recalculée."""
    return service_commande.ajouter_ligne(db, id_commande, donnees, stocks)


@router.put("/{id_commande}/lignes/{id_ligne}", response_model=CommandeReponse, responses=REPONSES_METIER)
def modifier_ligne(
    id_commande: int,
    id_ligne: int,
    donnees: LigneCommandeModification,
    db: Session = Depends(obtenir_db),
    stocks=Depends(obtenir_client_stocks),
):
    return service_commande.modifier_ligne(db, id_commande, id_ligne, donnees, stocks)


@router.delete("/{id_commande}/lignes/{id_ligne}", response_model=CommandeReponse, responses=REPONSES_METIER)
def supprimer_ligne(
    id_commande: int,
    id_ligne: int,
    db: Session = Depends(obtenir_db),
    stocks=Depends(obtenir_client_stocks),
):
    """Supprime une ligne (au moins une ligne doit rester) et renvoie la commande recalculée."""
    return service_commande.supprimer_ligne(db, id_commande, id_ligne, stocks)
