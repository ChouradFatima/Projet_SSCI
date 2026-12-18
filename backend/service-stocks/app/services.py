from typing import List, Optional

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models import (
    Entrepot,
    MouvementStock,
    Produit,
    StatutTransfert,
    Stock,
    TransfertStock,
    TypeMouvement,
)
from app.schemas import (
    AjustementRequest,
    EntrepotCreate,
    MouvementEntreeSortieRequest,
    ProduitCreate,
    ReservationRequest,
    StockCreate,
    TransfertStockCreate,
)


def _get_stock_or_404(db: Session, id_produit: int, id_entrepot: int) -> Stock:
    """Retourne le stock correspondant au couple (produit, entrepôt) ou lève 404."""
    stock = (
        db.query(Stock)
        .filter(Stock.id_produit == id_produit, Stock.id_entrepot == id_entrepot)
        .first()
    )
    if not stock:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Stock introuvable pour ce produit et cet entrepôt",
        )
    return stock


def _enregistrer_mouvement(
    db: Session,
    stock: Stock,
    type_mouvement: TypeMouvement,
    quantite: int,
    id_transfert: Optional[int] = None,
) -> MouvementStock:
    """Ajoute un enregistrement MouvementStock à la session sans commit."""
    mouvement = MouvementStock(
        type_mouvement=type_mouvement,
        quantite=quantite,
        id_stock=stock.id_stock,
        id_transfert=id_transfert,
    )
    db.add(mouvement)
    return mouvement


def create_produit(db: Session, data: ProduitCreate) -> Produit:
    """Crée un nouveau produit."""
    existant = db.query(Produit).filter(Produit.reference == data.reference).first()
    if existant:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Un produit avec cette référence existe déjà",
        )
    produit = Produit(**data.model_dump())
    db.add(produit)
    db.commit()
    db.refresh(produit)
    return produit


def get_produits(db: Session) -> List[Produit]:
    """Liste tous les produits."""
    return db.query(Produit).all()


def create_entrepot(db: Session, data: EntrepotCreate) -> Entrepot:
    """Crée un nouvel entrepôt."""
    entrepot = Entrepot(**data.model_dump())
    db.add(entrepot)
    db.commit()
    db.refresh(entrepot)
    return entrepot


def get_entrepots(db: Session) -> List[Entrepot]:
    """Liste tous les entrepôts."""
    return db.query(Entrepot).all()


def create_stock(db: Session, data: StockCreate) -> Stock:
    """Crée une ligne de stock pour un produit dans un entrepôt."""
    if not db.query(Produit).filter(Produit.id_produit == data.id_produit).first():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Produit introuvable",
        )
    if not db.query(Entrepot).filter(Entrepot.id_entrepot == data.id_entrepot).first():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Entrepôt introuvable",
        )
    existant = (
        db.query(Stock)
        .filter(
            Stock.id_produit == data.id_produit,
            Stock.id_entrepot == data.id_entrepot,
        )
        .first()
    )
    if existant:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Un stock existe déjà pour ce produit dans cet entrepôt",
        )
    if data.quantite_reservee > data.quantite:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="STOCK_INCOHERENT",
        )
    stock = Stock(**data.model_dump())
    db.add(stock)
    db.commit()
    db.refresh(stock)
    return stock


def get_stocks(
    db: Session,
    id_produit: Optional[int] = None,
    id_entrepot: Optional[int] = None,
) -> List[Stock]:
    """Liste les stocks avec filtrage optionnel par produit et/ou entrepôt."""
    requete = db.query(Stock)
    if id_produit is not None:
        requete = requete.filter(Stock.id_produit == id_produit)
    if id_entrepot is not None:
        requete = requete.filter(Stock.id_entrepot == id_entrepot)
    return requete.all()


def get_mouvements(db: Session, id_stock: Optional[int] = None) -> List[MouvementStock]:
    """Liste les mouvements de stock avec filtrage optionnel par stock."""
    requete = db.query(MouvementStock)
    if id_stock is not None:
        requete = requete.filter(MouvementStock.id_stock == id_stock)
    return requete.all()


def reserver_stock(db: Session, req: ReservationRequest) -> Stock:
    """Réserve une quantité disponible pour un produit dans un entrepôt."""
    stock = _get_stock_or_404(db, req.id_produit, req.id_entrepot)
    if stock.quantite_disponible < req.quantite:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="STOCK_INSUFFISANT",
        )
    stock.quantite_reservee += req.quantite
    _enregistrer_mouvement(db, stock, TypeMouvement.RESERVATION, req.quantite)
    db.commit()
    db.refresh(stock)
    return stock


def liberer_stock(db: Session, req: ReservationRequest) -> Stock:
    """Libère une quantité précédemment réservée."""
    stock = _get_stock_or_404(db, req.id_produit, req.id_entrepot)
    if stock.quantite_reservee < req.quantite:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="RESERVATION_INSUFFISANTE",
        )
    stock.quantite_reservee -= req.quantite
    _enregistrer_mouvement(db, stock, TypeMouvement.LIBERATION, req.quantite)
    db.commit()
    db.refresh(stock)
    return stock


def entree_stock(db: Session, req: MouvementEntreeSortieRequest) -> Stock:
    """Enregistre une entrée de stock (réception fournisseur)."""
    stock = _get_stock_or_404(db, req.id_produit, req.id_entrepot)
    stock.quantite += req.quantite
    _enregistrer_mouvement(db, stock, TypeMouvement.ENTREE, req.quantite)
    db.commit()
    db.refresh(stock)
    return stock


def sortie_stock(db: Session, req: MouvementEntreeSortieRequest) -> Stock:
    """Enregistre une sortie de stock (expédition livraison sur stock réservé)."""
    stock = _get_stock_or_404(db, req.id_produit, req.id_entrepot)
    if stock.quantite < req.quantite or stock.quantite_reservee < req.quantite:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="STOCK_INCOHERENT",
        )
    stock.quantite -= req.quantite
    stock.quantite_reservee -= req.quantite
    _enregistrer_mouvement(db, stock, TypeMouvement.SORTIE, req.quantite)
    db.commit()
    db.refresh(stock)
    return stock


def transferer_stock(db: Session, req: TransfertStockCreate) -> TransfertStock:
    """Transfère du stock disponible d'un entrepôt source vers un entrepôt destination."""
    if req.id_entrepot_source == req.id_entrepot_destination:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Les entrepôts source et destination doivent être différents",
        )

    stock_source = _get_stock_or_404(db, req.id_produit, req.id_entrepot_source)
    if stock_source.quantite_disponible < req.quantite:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="STOCK_INSUFFISANT",
        )

    if not db.query(Entrepot).filter(Entrepot.id_entrepot == req.id_entrepot_destination).first():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Entrepôt destination introuvable",
        )

    transfert = TransfertStock(
        id_produit=req.id_produit,
        id_entrepot_source=req.id_entrepot_source,
        id_entrepot_destination=req.id_entrepot_destination,
        quantite=req.quantite,
        statut=StatutTransfert.EXECUTE,
    )
    db.add(transfert)
    db.flush()

    stock_source.quantite -= req.quantite

    stock_dest = (
        db.query(Stock)
        .filter(
            Stock.id_produit == req.id_produit,
            Stock.id_entrepot == req.id_entrepot_destination,
        )
        .first()
    )
    if not stock_dest:
        stock_dest = Stock(
            id_produit=req.id_produit,
            id_entrepot=req.id_entrepot_destination,
            quantite=0,
        )
        db.add(stock_dest)
        db.flush()

    stock_dest.quantite += req.quantite

    _enregistrer_mouvement(
        db,
        stock_source,
        TypeMouvement.TRANSFERT,
        req.quantite,
        id_transfert=transfert.id_transfert,
    )
    _enregistrer_mouvement(
        db,
        stock_dest,
        TypeMouvement.TRANSFERT,
        req.quantite,
        id_transfert=transfert.id_transfert,
    )

    db.commit()
    db.refresh(transfert)
    return transfert


def ajuster_stock(db: Session, req: AjustementRequest) -> Stock:
    """Ajuste la quantité physique d'un stock suite à un inventaire."""
    stock = _get_stock_or_404(db, req.id_produit, req.id_entrepot)
    if req.quantite_comptee < stock.quantite_reservee:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="QUANTITE_INFERIEURE_AUX_RESERVATIONS",
        )
    ecart = abs(req.quantite_comptee - stock.quantite)
    stock.quantite = req.quantite_comptee
    _enregistrer_mouvement(db, stock, TypeMouvement.AJUSTEMENT, ecart)
    db.commit()
    db.refresh(stock)
    return stock
