"""Commandes fournisseur : création, suivi des statuts, réception de marchandise."""

from datetime import date
from typing import Optional
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import CommandeFournisseur, Fournisseur, LigneCommandeFournisseur
from app.schemas import (
    ChangementStatut,
    CommandeFournisseurCreate,
    CommandeFournisseurOut,
    ReceptionRequest,
    StatutCommande,
)
from app.services import stocks_client
from app.services.stocks_client import StocksIndisponible

router = APIRouter(prefix="/api/appro/commandes-fournisseur", tags=["Commandes fournisseur"])

# Transitions autorisées entre statuts.
TRANSITIONS = {
    "BROUILLON": {"ENVOYEE", "ANNULEE"},
    "ENVOYEE": {"CONFIRMEE", "REFUSEE", "ANNULEE"},
    "CONFIRMEE": {"EXPEDIEE", "EN_RETARD", "ANNULEE"},
    "EXPEDIEE": {"LIVREE", "EN_RETARD"},
    "EN_RETARD": {"EXPEDIEE", "LIVREE", "ANNULEE"},
    "LIVREE": set(),
    "REFUSEE": set(),
    "ANNULEE": set(),
}
STATUTS_RECEPTION = {"CONFIRMEE", "EXPEDIEE", "EN_RETARD"}


def _obtenir(db: Session, id_commande: int) -> CommandeFournisseur:
    c = db.get(CommandeFournisseur, id_commande)
    if c is None:
        raise HTTPException(status_code=404, detail=f"Commande fournisseur {id_commande} introuvable")
    return c


@router.post("", response_model=CommandeFournisseurOut, status_code=201)
def creer_commande(corps: CommandeFournisseurCreate, db: Session = Depends(get_db)):
    """Crée une commande au statut BROUILLON avec ses lignes."""
    fournisseur = db.get(Fournisseur, corps.id_fournisseur)
    if fournisseur is None:
        raise HTTPException(status_code=404, detail=f"Fournisseur {corps.id_fournisseur} introuvable")
    if fournisseur.statut != "ACTIF":
        raise HTTPException(status_code=409, detail=f"Le fournisseur est {fournisseur.statut}, commande impossible")
    date_commande = corps.date_commande or date.today()
    if corps.date_livraison_prevue and corps.date_livraison_prevue < date_commande:
        raise HTTPException(status_code=422, detail="date_livraison_prevue doit être postérieure à date_commande")

    commande = CommandeFournisseur(
        numero=corps.numero or uuid4().hex,  # remplacé par un numéro lisible juste après
        date_commande=date_commande,
        date_livraison_prevue=corps.date_livraison_prevue,
        statut="BROUILLON",
        id_fournisseur=corps.id_fournisseur,
        id_entrepot=corps.id_entrepot,
        id_responsable_achats=corps.id_responsable_achats,
        lignes=[LigneCommandeFournisseur(**l.model_dump()) for l in corps.lignes],
    )
    db.add(commande)
    try:
        db.flush()
        if not corps.numero:
            commande.numero = f"CF-{date_commande:%Y%m%d}-{commande.id_commande_fournisseur:05d}"
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Ce numéro de commande existe déjà") from exc
    db.refresh(commande)
    return commande


@router.get("", response_model=list[CommandeFournisseurOut])
def lister_commandes(
    id_fournisseur: Optional[int] = None,
    statut: Optional[StatutCommande] = None,
    db: Session = Depends(get_db),
):
    requete = db.query(CommandeFournisseur)
    if id_fournisseur is not None:
        requete = requete.filter(CommandeFournisseur.id_fournisseur == id_fournisseur)
    if statut:
        requete = requete.filter(CommandeFournisseur.statut == statut.value)
    return requete.order_by(CommandeFournisseur.id_commande_fournisseur.desc()).all()


@router.post("/retards/detecter")
def detecter_retards(db: Session = Depends(get_db)):
    """Passe en EN_RETARD les commandes CONFIRMEE / EXPEDIEE dont la livraison prévue est dépassée."""
    en_retard = (
        db.query(CommandeFournisseur)
        .filter(
            CommandeFournisseur.statut.in_(["CONFIRMEE", "EXPEDIEE"]),
            CommandeFournisseur.date_livraison_prevue.isnot(None),
            CommandeFournisseur.date_livraison_prevue < date.today(),
        )
        .all()
    )
    for c in en_retard:
        c.statut = "EN_RETARD"
    db.commit()
    return {"nb_commandes_en_retard": len(en_retard), "ids": [c.id_commande_fournisseur for c in en_retard]}


@router.get("/{id_commande}", response_model=CommandeFournisseurOut)
def lire_commande(id_commande: int, db: Session = Depends(get_db)):
    return _obtenir(db, id_commande)


@router.patch("/{id_commande}/statut", response_model=CommandeFournisseurOut)
def changer_statut(id_commande: int, corps: ChangementStatut, db: Session = Depends(get_db)):
    """Change le statut en respectant les transitions autorisées (LIVREE passe par la réception)."""
    commande = _obtenir(db, id_commande)
    nouveau = corps.statut.value
    if nouveau == "LIVREE":
        raise HTTPException(status_code=409, detail="Le statut LIVREE est posé par la réception de la marchandise")
    if nouveau not in TRANSITIONS[commande.statut]:
        raise HTTPException(status_code=409, detail=f"Transition impossible : {commande.statut} -> {nouveau}")
    commande.statut = nouveau
    db.commit()
    db.refresh(commande)
    return commande


@router.post("/{id_commande}/reception", response_model=CommandeFournisseurOut)
def receptionner(id_commande: int, corps: ReceptionRequest, db: Session = Depends(get_db)):
    """Réception (partielle ou totale) : enregistre les quantités et déclenche l'entrée en stock.

    Chaque ligne est d'abord enregistrée dans le service Stocks, puis sauvegardée ici. Si le
    service Stocks échoue, les lignes déjà traitées restent cohérentes (stock et commande) et
    la réception s'arrête avec une erreur 502 : il suffit de la renvoyer pour les lignes restantes.
    Quand tout est reçu, la commande passe à LIVREE.
    """
    commande = _obtenir(db, id_commande)
    if commande.statut not in STATUTS_RECEPTION:
        raise HTTPException(status_code=409, detail=f"Réception impossible pour une commande {commande.statut}")

    lignes = {l.id_ligne: l for l in commande.lignes}
    # Vérifications avant tout appel externe.
    for r in corps.lignes:
        ligne = lignes.get(r.id_ligne)
        if ligne is None:
            raise HTTPException(status_code=404, detail=f"Ligne {r.id_ligne} absente de cette commande")
        reste = ligne.quantite_commandee - ligne.quantite_recue
        if r.quantite_recue > reste:
            raise HTTPException(
                status_code=422,
                detail=f"Ligne {r.id_ligne} : {r.quantite_recue} reçus pour {reste} restant à recevoir",
            )

    traitees = []
    for r in corps.lignes:
        ligne = lignes[r.id_ligne]
        try:
            stocks_client.entree_stock(ligne.id_produit, commande.id_entrepot, r.quantite_recue)
        except StocksIndisponible as exc:
            raise HTTPException(
                status_code=502,
                detail={"message": str(exc), "lignes_deja_traitees": traitees},
            ) from exc
        ligne.quantite_recue += r.quantite_recue
        if all(l.quantite_recue >= l.quantite_commandee for l in commande.lignes):
            commande.statut = "LIVREE"
        db.commit()
        traitees.append(r.id_ligne)

    db.refresh(commande)
    return commande


@router.delete("/{id_commande}", status_code=204)
def supprimer_commande(id_commande: int, db: Session = Depends(get_db)):
    """Supprime une commande BROUILLON (les autres s'annulent)."""
    commande = _obtenir(db, id_commande)
    if commande.statut != "BROUILLON":
        raise HTTPException(status_code=409, detail="Seule une commande BROUILLON peut être supprimée ; utilisez ANNULEE")
    db.delete(commande)
    db.commit()
    return Response(status_code=204)
