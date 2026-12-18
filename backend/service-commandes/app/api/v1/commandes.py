from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.base_de_donnees import obtenir_db
from app.schemas.commande_client import CommandeCreation, CommandeReponse
from app.services import service_client, service_commande

router = APIRouter(prefix="/api/orders", tags=["Commandes"])


@router.get("", response_model=List[CommandeReponse])
def lister_commandes(db: Session = Depends(obtenir_db)):
    return service_commande.lister_commandes(db)


@router.get("/{id_commande}", response_model=CommandeReponse)
def obtenir_commande(id_commande: int, db: Session = Depends(obtenir_db)):
    commande = service_commande.obtenir_commande(db, id_commande)
    if not commande:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Commande introuvable")
    return commande


@router.post("", response_model=CommandeReponse, status_code=status.HTTP_201_CREATED)
def creer_commande(donnees: CommandeCreation, db: Session = Depends(obtenir_db)):
    client = service_client.obtenir_client(db, donnees.id_client)
    if not client:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Client introuvable")
    return service_commande.creer_commande(db, donnees)
