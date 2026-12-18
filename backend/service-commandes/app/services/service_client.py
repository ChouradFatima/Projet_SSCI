from typing import List, Optional

from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.modeles.client import Client
from app.schemas.client import ClientCreation, ClientModification


def _conflit(code: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_409_CONFLICT, detail=code)


def _verifier_email_disponible(db: Session, email: Optional[str], id_client_exclu: Optional[int] = None) -> None:
    """Lève 409 EMAIL_DEJA_UTILISE si un autre client utilise déjà cet email."""
    if not email:
        return
    requete = db.query(Client).filter(Client.email == email)
    if id_client_exclu is not None:
        requete = requete.filter(Client.id_client != id_client_exclu)
    if requete.first():
        raise _conflit("EMAIL_DEJA_UTILISE")


def _valider(db: Session) -> None:
    """Commit avec filet de sécurité : une violation d'unicité concurrente devient un 409, pas un 500."""
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise _conflit("EMAIL_DEJA_UTILISE")


def lister_clients(db: Session) -> List[Client]:
    return db.query(Client).all()


def obtenir_client(db: Session, id_client: int) -> Optional[Client]:
    return db.query(Client).filter(Client.id_client == id_client).first()


def creer_client(db: Session, donnees: ClientCreation) -> Client:
    _verifier_email_disponible(db, donnees.email)
    client = Client(**donnees.model_dump())
    db.add(client)
    _valider(db)
    db.refresh(client)
    return client


def modifier_client(db: Session, id_client: int, donnees: ClientModification) -> Optional[Client]:
    client = obtenir_client(db, id_client)
    if not client:
        return None
    champs = donnees.model_dump(exclude_unset=True)
    if "email" in champs:
        _verifier_email_disponible(db, champs["email"], id_client_exclu=id_client)
    for champ, valeur in champs.items():
        setattr(client, champ, valeur)
    _valider(db)
    db.refresh(client)
    return client


def supprimer_client(db: Session, id_client: int) -> bool:
    client = obtenir_client(db, id_client)
    if not client:
        return False
    if client.commandes:
        raise _conflit("CLIENT_A_DES_COMMANDES")
    db.delete(client)
    db.commit()
    return True
