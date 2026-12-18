from typing import List, Optional
from sqlalchemy.orm import Session

from app.modeles.client import Client
from app.schemas.client import ClientCreation, ClientModification


def lister_clients(db: Session) -> List[Client]:
    return db.query(Client).all()


def obtenir_client(db: Session, id_client: int) -> Optional[Client]:
    return db.query(Client).filter(Client.id_client == id_client).first()


def creer_client(db: Session, donnees: ClientCreation) -> Client:
    client = Client(**donnees.model_dump())
    db.add(client)
    db.commit()
    db.refresh(client)
    return client


def modifier_client(db: Session, id_client: int, donnees: ClientModification) -> Optional[Client]:
    client = obtenir_client(db, id_client)
    if not client:
        return None
    for champ, valeur in donnees.model_dump(exclude_unset=True).items():
        setattr(client, champ, valeur)
    db.commit()
    db.refresh(client)
    return client


def supprimer_client(db: Session, id_client: int) -> bool:
    client = obtenir_client(db, id_client)
    if not client:
        return False
    db.delete(client)
    db.commit()
    return True
