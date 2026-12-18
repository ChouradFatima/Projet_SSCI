"""CRUD des fournisseurs."""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Fournisseur
from app.schemas import FournisseurCreate, FournisseurOut, FournisseurUpdate, StatutFournisseur

router = APIRouter(prefix="/api/appro/fournisseurs", tags=["Fournisseurs"])


def _obtenir(db: Session, id_fournisseur: int) -> Fournisseur:
    f = db.get(Fournisseur, id_fournisseur)
    if f is None:
        raise HTTPException(status_code=404, detail=f"Fournisseur {id_fournisseur} introuvable")
    return f


def _enregistrer(db: Session) -> None:
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Un fournisseur avec cet ICE existe déjà") from exc


@router.post("", response_model=FournisseurOut, status_code=201)
def creer_fournisseur(corps: FournisseurCreate, db: Session = Depends(get_db)):
    f = Fournisseur(**corps.model_dump())
    db.add(f)
    _enregistrer(db)
    db.refresh(f)
    return f


@router.get("", response_model=list[FournisseurOut])
def lister_fournisseurs(
    statut: Optional[StatutFournisseur] = None,
    ville: Optional[str] = None,
    region: Optional[str] = None,
    q: Optional[str] = None,
    db: Session = Depends(get_db),
):
    """Liste filtrable (statut, ville, région, recherche sur le nom)."""
    requete = db.query(Fournisseur)
    if statut:
        requete = requete.filter(Fournisseur.statut == statut.value)
    if ville:
        requete = requete.filter(Fournisseur.ville == ville)
    if region:
        requete = requete.filter(Fournisseur.region == region)
    if q:
        requete = requete.filter(Fournisseur.nom.ilike(f"%{q}%"))
    return requete.order_by(Fournisseur.id_fournisseur).all()


@router.get("/{id_fournisseur}", response_model=FournisseurOut)
def lire_fournisseur(id_fournisseur: int, db: Session = Depends(get_db)):
    return _obtenir(db, id_fournisseur)


@router.patch("/{id_fournisseur}", response_model=FournisseurOut)
def modifier_fournisseur(id_fournisseur: int, corps: FournisseurUpdate, db: Session = Depends(get_db)):
    """Mise à jour partielle : seuls les champs envoyés changent."""
    f = _obtenir(db, id_fournisseur)
    for champ, valeur in corps.model_dump(exclude_unset=True).items():
        if valeur is None and champ in ("ice", "nom", "statut"):
            raise HTTPException(status_code=422, detail=f"{champ} ne peut pas être vide")
        setattr(f, champ, valeur)
    _enregistrer(db)
    db.refresh(f)
    return f


@router.delete("/{id_fournisseur}", status_code=204)
def supprimer_fournisseur(id_fournisseur: int, db: Session = Depends(get_db)):
    """Supprime un fournisseur sans historique. Sinon, le passer en INACTIF."""
    f = _obtenir(db, id_fournisseur)
    if f.contrats or f.commandes:
        raise HTTPException(
            status_code=409,
            detail="Ce fournisseur a des contrats ou des commandes : passez son statut à INACTIF au lieu de le supprimer",
        )
    db.delete(f)
    db.commit()
    return Response(status_code=204)
