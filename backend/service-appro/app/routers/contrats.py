"""CRUD des contrats fournisseurs."""

from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Contrat, Fournisseur
from app.schemas import ContratCreate, ContratOut, ContratUpdate

router = APIRouter(prefix="/api/appro/contrats", tags=["Contrats"])


def _obtenir(db: Session, id_contrat: int) -> Contrat:
    c = db.get(Contrat, id_contrat)
    if c is None:
        raise HTTPException(status_code=404, detail=f"Contrat {id_contrat} introuvable")
    return c


def _enregistrer(db: Session) -> None:
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="Un contrat avec cette référence existe déjà") from exc


@router.post("", response_model=ContratOut, status_code=201)
def creer_contrat(corps: ContratCreate, db: Session = Depends(get_db)):
    if db.get(Fournisseur, corps.id_fournisseur) is None:
        raise HTTPException(status_code=404, detail=f"Fournisseur {corps.id_fournisseur} introuvable")
    c = Contrat(**corps.model_dump())
    db.add(c)
    _enregistrer(db)
    db.refresh(c)
    return c


@router.get("", response_model=list[ContratOut])
def lister_contrats(
    id_fournisseur: Optional[int] = None,
    en_cours: Optional[bool] = None,
    db: Session = Depends(get_db),
):
    """Liste filtrable : par fournisseur, ou uniquement les contrats en cours aujourd'hui."""
    requete = db.query(Contrat)
    if id_fournisseur is not None:
        requete = requete.filter(Contrat.id_fournisseur == id_fournisseur)
    if en_cours:
        aujourdhui = date.today()
        requete = requete.filter(Contrat.date_debut <= aujourdhui, Contrat.date_fin >= aujourdhui)
    return requete.order_by(Contrat.id_contrat).all()


@router.get("/{id_contrat}", response_model=ContratOut)
def lire_contrat(id_contrat: int, db: Session = Depends(get_db)):
    return _obtenir(db, id_contrat)


@router.patch("/{id_contrat}", response_model=ContratOut)
def modifier_contrat(id_contrat: int, corps: ContratUpdate, db: Session = Depends(get_db)):
    c = _obtenir(db, id_contrat)
    modifs = corps.model_dump(exclude_unset=True)
    for champ in ("reference", "objet", "devise", "date_debut", "date_fin", "delai_paiement_jours"):
        if champ in modifs and modifs[champ] is None:
            raise HTTPException(status_code=422, detail=f"{champ} ne peut pas être vide")
    debut = modifs.get("date_debut", c.date_debut)
    fin = modifs.get("date_fin", c.date_fin)
    if fin < debut:
        raise HTTPException(status_code=422, detail="date_fin doit être postérieure ou égale à date_debut")
    for champ, valeur in modifs.items():
        setattr(c, champ, valeur)
    _enregistrer(db)
    db.refresh(c)
    return c


@router.delete("/{id_contrat}", status_code=204)
def supprimer_contrat(id_contrat: int, db: Session = Depends(get_db)):
    db.delete(_obtenir(db, id_contrat))
    db.commit()
    return Response(status_code=204)
