from decimal import Decimal
from typing import List, Optional
from sqlalchemy.orm import Session, joinedload

from app.enums.statut_commande import StatutCommande
from app.modeles.commande_client import CommandeClient
from app.modeles.historique_statut import HistoriqueStatut
from app.modeles.ligne_commande import LigneCommande
from app.schemas.commande_client import CommandeCreation


def lister_commandes(db: Session) -> List[CommandeClient]:
    return (
        db.query(CommandeClient)
        .options(
            joinedload(CommandeClient.lignes),
            joinedload(CommandeClient.historiques),
        )
        .all()
    )


def obtenir_commande(db: Session, id_commande: int) -> Optional[CommandeClient]:
    return (
        db.query(CommandeClient)
        .options(
            joinedload(CommandeClient.lignes),
            joinedload(CommandeClient.historiques),
        )
        .filter(CommandeClient.id_commande == id_commande)
        .first()
    )


def creer_commande(db: Session, donnees: CommandeCreation) -> CommandeClient:
    montant_total = sum(
        (ligne.prix_unitaire * Decimal(ligne.quantite) for ligne in donnees.lignes),
        Decimal("0.00"),
    ).quantize(Decimal("0.01"))

    commande = CommandeClient(
        id_client=donnees.id_client,
        statut=StatutCommande.EN_ATTENTE.value,
        montant_total=montant_total,
    )
    db.add(commande)
    db.flush()  # Pour récupérer commande.id_commande avant le commit

    for ligne_donnees in donnees.lignes:
        ligne = LigneCommande(
            id_commande=commande.id_commande,
            id_produit=ligne_donnees.id_produit,
            quantite=ligne_donnees.quantite,
            prix_unitaire=ligne_donnees.prix_unitaire,
        )
        db.add(ligne)

    historique_initial = HistoriqueStatut(
        id_commande=commande.id_commande,
        ancien_statut=None,
        nouveau_statut=StatutCommande.EN_ATTENTE.value,
        id_utilisateur=donnees.id_utilisateur,
    )
    db.add(historique_initial)

    db.commit()
    return obtenir_commande(db, commande.id_commande)
