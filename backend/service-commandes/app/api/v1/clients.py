from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.base_de_donnees import obtenir_db
from app.schemas.client import ClientCreation, ClientModification, ClientReponse
from app.services import service_client

router = APIRouter(prefix="/api/clients", tags=["Clients"])


@router.get("", response_model=List[ClientReponse])
def lister_clients(db: Session = Depends(obtenir_db)):
    return service_client.lister_clients(db)


@router.get("/{id_client}", response_model=ClientReponse)
def obtenir_client(id_client: int, db: Session = Depends(obtenir_db)):
    client = service_client.obtenir_client(db, id_client)
    if not client:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Client introuvable")
    return client


@router.post(
    "",
    response_model=ClientReponse,
    status_code=status.HTTP_201_CREATED,
    responses={409: {"description": "Email déjà utilisé (EMAIL_DEJA_UTILISE)"}},
)
def creer_client(donnees: ClientCreation, db: Session = Depends(obtenir_db)):
    return service_client.creer_client(db, donnees)


@router.put(
    "/{id_client}",
    response_model=ClientReponse,
    responses={409: {"description": "Email déjà utilisé (EMAIL_DEJA_UTILISE)"}},
)
def modifier_client(id_client: int, donnees: ClientModification, db: Session = Depends(obtenir_db)):
    client = service_client.modifier_client(db, id_client, donnees)
    if not client:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Client introuvable")
    return client


@router.delete(
    "/{id_client}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={409: {"description": "Le client possède des commandes (CLIENT_A_DES_COMMANDES)"}},
)
def supprimer_client(id_client: int, db: Session = Depends(obtenir_db)):
    supprime = service_client.supprimer_client(db, id_client)
    if not supprime:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Client introuvable")
