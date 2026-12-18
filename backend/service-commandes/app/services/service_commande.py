from decimal import Decimal
from typing import Callable, List, Optional, Sequence

from fastapi import HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.enums.statut_commande import (
    STATUTS_AVEC_RESERVATION,
    TRANSITIONS_AUTORISEES,
    StatutCommande,
)
from app.modeles.client import Client
from app.modeles.commande_client import CommandeClient
from app.modeles.historique_statut import HistoriqueStatut
from app.modeles.ligne_commande import LigneCommande
from app.schemas.commande_client import ChangementStatut, CommandeCreation, CommandeModification
from app.schemas.ligne_commande import LigneCommandeCreation, LigneCommandeModification
from app.services.client_stocks import ErreurServiceStocks, LigneStock, compenser_sans_echec


# --- Utilitaires internes ------------------------------------------------------
def _conflit(detail) -> HTTPException:
    return HTTPException(status_code=status.HTTP_409_CONFLICT, detail=detail)


def _introuvable(detail: str) -> HTTPException:
    return HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=detail)


def _lignes_stock(lignes: Sequence) -> List[LigneStock]:
    return [(ligne.id_produit, ligne.quantite) for ligne in lignes]


def _calculer_montant(lignes: Sequence) -> Decimal:
    return sum(
        (Decimal(ligne.prix_unitaire) * Decimal(ligne.quantite) for ligne in lignes),
        Decimal("0.00"),
    ).quantize(Decimal("0.01"))


def _obtenir_commande_ou_404(db: Session, id_commande: int) -> CommandeClient:
    commande = obtenir_commande(db, id_commande)
    if not commande:
        raise _introuvable("Commande introuvable")
    return commande


def _verifier_modifiable(commande: CommandeClient) -> None:
    if commande.statut != StatutCommande.EN_ATTENTE.value:
        raise _conflit({"code": "COMMANDE_NON_MODIFIABLE", "statut_actuel": commande.statut})


def _valider(db: Session, compensation: Optional[Callable[[], None]] = None, description: str = "") -> None:
    """Commit ; en cas d'échec, rollback puis compensation côté service-stocks."""
    try:
        db.commit()
    except Exception:
        db.rollback()
        if compensation:
            compenser_sans_echec(compensation, description)
        raise


def _remplacer_reservation(stocks, anciennes: List[LigneStock], nouvelles: List[LigneStock]) -> None:
    """Libère l'ancienne réservation puis réserve la nouvelle ; restaure l'ancienne si la nouvelle échoue."""
    if sorted(anciennes) == sorted(nouvelles):
        return
    stocks.liberer(anciennes)
    try:
        stocks.reserver(nouvelles)
    except ErreurServiceStocks:
        compenser_sans_echec(lambda: stocks.reserver(anciennes), "re-réservation des anciennes lignes")
        raise


# --- Lecture -------------------------------------------------------------------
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


# --- Commandes -----------------------------------------------------------------
def creer_commande(db: Session, donnees: CommandeCreation, stocks) -> CommandeClient:
    lignes_stock = _lignes_stock(donnees.lignes)
    # 1. Réservation dans service-stocks : si elle échoue, aucune commande n'est créée.
    stocks.reserver(lignes_stock)

    # 2. Persistance de la commande, des lignes et de la première ligne d'historique.
    try:
        commande = CommandeClient(
            id_client=donnees.id_client,
            statut=StatutCommande.EN_ATTENTE.value,
            montant_total=_calculer_montant(donnees.lignes),
        )
        db.add(commande)
        db.flush()  # Pour récupérer commande.id_commande avant le commit

        for ligne_donnees in donnees.lignes:
            db.add(
                LigneCommande(
                    id_commande=commande.id_commande,
                    id_produit=ligne_donnees.id_produit,
                    quantite=ligne_donnees.quantite,
                    prix_unitaire=ligne_donnees.prix_unitaire,
                )
            )

        db.add(
            HistoriqueStatut(
                id_commande=commande.id_commande,
                ancien_statut=None,
                nouveau_statut=StatutCommande.EN_ATTENTE.value,
                id_utilisateur=donnees.id_utilisateur,
            )
        )
        db.commit()
    except Exception:
        db.rollback()
        compenser_sans_echec(lambda: stocks.liberer(lignes_stock), "libération après échec de création")
        raise

    return obtenir_commande(db, commande.id_commande)


def modifier_commande(db: Session, id_commande: int, donnees: CommandeModification, stocks) -> CommandeClient:
    commande = _obtenir_commande_ou_404(db, id_commande)
    _verifier_modifiable(commande)
    champs = donnees.model_dump(exclude_unset=True)

    if champs.get("id_client") is not None:
        if not db.query(Client).filter(Client.id_client == donnees.id_client).first():
            raise _introuvable("Client introuvable")
        commande.id_client = donnees.id_client

    compensation = None
    if donnees.lignes is not None:
        anciennes = _lignes_stock(commande.lignes)
        nouvelles = _lignes_stock(donnees.lignes)
        _remplacer_reservation(stocks, anciennes, nouvelles)
        compensation = lambda: _remplacer_reservation(stocks, nouvelles, anciennes)  # noqa: E731

        commande.lignes.clear()
        for ligne_donnees in donnees.lignes:
            commande.lignes.append(LigneCommande(**ligne_donnees.model_dump()))
        commande.montant_total = _calculer_montant(commande.lignes)

    _valider(db, compensation, "restauration de la réservation précédente")
    return obtenir_commande(db, id_commande)


def supprimer_commande(db: Session, id_commande: int, stocks) -> None:
    commande = _obtenir_commande_ou_404(db, id_commande)
    if commande.statut not in (StatutCommande.EN_ATTENTE.value, StatutCommande.ANNULEE.value):
        raise _conflit({"code": "COMMANDE_NON_SUPPRIMABLE", "statut_actuel": commande.statut})

    compensation = None
    if commande.statut == StatutCommande.EN_ATTENTE.value:
        lignes_stock = _lignes_stock(commande.lignes)
        stocks.liberer(lignes_stock)
        compensation = lambda: stocks.reserver(lignes_stock)  # noqa: E731

    db.delete(commande)
    _valider(db, compensation, "re-réservation après échec de suppression")


def changer_statut(db: Session, id_commande: int, donnees: ChangementStatut, stocks) -> CommandeClient:
    commande = _obtenir_commande_ou_404(db, id_commande)
    ancien = StatutCommande(commande.statut)
    nouveau = donnees.nouveau_statut

    if nouveau not in TRANSITIONS_AUTORISEES[ancien]:
        raise _conflit(
            {
                "code": "TRANSITION_INVALIDE",
                "statut_actuel": ancien.value,
                "statut_demande": nouveau.value,
            }
        )

    lignes_stock = _lignes_stock(commande.lignes)
    compensation = None
    if nouveau == StatutCommande.ANNULEE and ancien in STATUTS_AVEC_RESERVATION:
        stocks.liberer(lignes_stock)
        compensation = lambda: stocks.reserver(lignes_stock)  # noqa: E731
    elif nouveau == StatutCommande.EXPEDIEE:
        # Sortie physique du stock réservé (scénario « expédition » de service-stocks).
        stocks.sortir(lignes_stock)

    commande.statut = nouveau.value
    db.add(
        HistoriqueStatut(
            id_commande=commande.id_commande,
            ancien_statut=ancien.value,
            nouveau_statut=nouveau.value,
            id_utilisateur=donnees.id_utilisateur,
        )
    )
    _valider(db, compensation, "re-réservation après échec du changement de statut")
    return obtenir_commande(db, id_commande)


# --- Lignes de commande --------------------------------------------------------
def _obtenir_ligne_ou_404(commande: CommandeClient, id_ligne: int) -> LigneCommande:
    for ligne in commande.lignes:
        if ligne.id_ligne == id_ligne:
            return ligne
    raise _introuvable("Ligne de commande introuvable")


def lister_lignes(db: Session, id_commande: int) -> List[LigneCommande]:
    return list(_obtenir_commande_ou_404(db, id_commande).lignes)


def ajouter_ligne(db: Session, id_commande: int, donnees: LigneCommandeCreation, stocks) -> CommandeClient:
    commande = _obtenir_commande_ou_404(db, id_commande)
    _verifier_modifiable(commande)

    nouvelle = [(donnees.id_produit, donnees.quantite)]
    stocks.reserver(nouvelle)

    commande.lignes.append(LigneCommande(**donnees.model_dump()))
    commande.montant_total = _calculer_montant(commande.lignes)
    _valider(db, lambda: stocks.liberer(nouvelle), "libération de la ligne ajoutée")
    return obtenir_commande(db, id_commande)


def modifier_ligne(
    db: Session, id_commande: int, id_ligne: int, donnees: LigneCommandeModification, stocks
) -> CommandeClient:
    commande = _obtenir_commande_ou_404(db, id_commande)
    _verifier_modifiable(commande)
    ligne = _obtenir_ligne_ou_404(commande, id_ligne)

    champs = {k: v for k, v in donnees.model_dump(exclude_unset=True).items() if v is not None}
    ancienne = [(ligne.id_produit, ligne.quantite)]
    nouvelle = [(champs.get("id_produit", ligne.id_produit), champs.get("quantite", ligne.quantite))]
    _remplacer_reservation(stocks, ancienne, nouvelle)

    for champ, valeur in champs.items():
        setattr(ligne, champ, valeur)
    commande.montant_total = _calculer_montant(commande.lignes)
    _valider(
        db,
        lambda: _remplacer_reservation(stocks, nouvelle, ancienne),
        "restauration de la réservation de la ligne",
    )
    return obtenir_commande(db, id_commande)


def supprimer_ligne(db: Session, id_commande: int, id_ligne: int, stocks) -> CommandeClient:
    commande = _obtenir_commande_ou_404(db, id_commande)
    _verifier_modifiable(commande)
    ligne = _obtenir_ligne_ou_404(commande, id_ligne)
    if len(commande.lignes) == 1:
        raise _conflit({"code": "COMMANDE_SANS_LIGNE", "message": "Une commande doit garder au moins une ligne"})

    retiree = [(ligne.id_produit, ligne.quantite)]
    stocks.liberer(retiree)

    commande.lignes.remove(ligne)
    commande.montant_total = _calculer_montant(commande.lignes)
    _valider(db, lambda: stocks.reserver(retiree), "re-réservation de la ligne supprimée")
    return obtenir_commande(db, id_commande)
