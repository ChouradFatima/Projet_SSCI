from datetime import datetime, timezone
from enum import Enum

from sqlalchemy import (
    Column,
    DateTime,
    Enum as SQLEnum,
    Float,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from app.database import Base


class TypeMouvement(str, Enum):
    ENTREE = "ENTREE"
    SORTIE = "SORTIE"
    TRANSFERT = "TRANSFERT"
    AJUSTEMENT = "AJUSTEMENT"
    RESERVATION = "RESERVATION"
    LIBERATION = "LIBERATION"


class NiveauRisque(str, Enum):
    ELEVE = "ELEVE"
    MOYEN = "MOYEN"
    FAIBLE = "FAIBLE"


class StatutTransfert(str, Enum):
    EN_ATTENTE = "EN_ATTENTE"
    VALIDE = "VALIDE"
    EXECUTE = "EXECUTE"
    ANNULE = "ANNULE"


class Produit(Base):
    __tablename__ = "produit"

    id_produit = Column(Integer, primary_key=True, index=True)
    reference = Column(String, unique=True, nullable=False, index=True)
    nom = Column(String, nullable=False)
    categorie = Column(String, nullable=False)
    prix = Column(Float, nullable=False)
    poids = Column(Float, nullable=False)
    volume = Column(Float, nullable=False)

    stocks = relationship("Stock", back_populates="produit")
    transferts = relationship("TransfertStock", back_populates="produit")


class Entrepot(Base):
    __tablename__ = "entrepot"

    id_entrepot = Column(Integer, primary_key=True, index=True)
    nom_entrepot = Column(String, nullable=False)
    localisation = Column(String, nullable=False)
    capacite = Column(Integer, nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)

    stocks = relationship("Stock", back_populates="entrepot")
    transferts_sortants = relationship(
        "TransfertStock",
        foreign_keys="TransfertStock.id_entrepot_source",
        back_populates="entrepot_source",
    )
    transferts_entrants = relationship(
        "TransfertStock",
        foreign_keys="TransfertStock.id_entrepot_destination",
        back_populates="entrepot_destination",
    )


class Stock(Base):
    __tablename__ = "stock"
    __table_args__ = (
        UniqueConstraint("id_produit", "id_entrepot", name="uq_stock_produit_entrepot"),
    )

    id_stock = Column(Integer, primary_key=True, index=True)
    quantite = Column(Integer, default=0, nullable=False)
    quantite_reservee = Column(Integer, default=0, nullable=False)
    stock_securite = Column(Integer, default=0, nullable=False)
    seuil_reappro = Column(Integer, default=0, nullable=False)
    date_maj = Column(
        DateTime,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )
    id_produit = Column(Integer, ForeignKey("produit.id_produit"), nullable=False)
    id_entrepot = Column(Integer, ForeignKey("entrepot.id_entrepot"), nullable=False)

    @property
    def quantite_disponible(self) -> int:
        return self.quantite - self.quantite_reservee

    produit = relationship("Produit", back_populates="stocks")
    entrepot = relationship("Entrepot", back_populates="stocks")
    mouvements = relationship("MouvementStock", back_populates="stock")
    alertes = relationship("AlerteRupture", back_populates="stock")


class TransfertStock(Base):
    __tablename__ = "transfert_stock"

    id_transfert = Column(Integer, primary_key=True, index=True)
    quantite = Column(Integer, nullable=False)
    date_demande = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    statut = Column(
        SQLEnum(StatutTransfert),
        default=StatutTransfert.EN_ATTENTE,
        nullable=False,
    )
    id_produit = Column(Integer, ForeignKey("produit.id_produit"), nullable=False)
    id_entrepot_source = Column(Integer, ForeignKey("entrepot.id_entrepot"), nullable=False)
    id_entrepot_destination = Column(Integer, ForeignKey("entrepot.id_entrepot"), nullable=False)

    produit = relationship("Produit", back_populates="transferts")
    entrepot_source = relationship(
        "Entrepot",
        foreign_keys=[id_entrepot_source],
        back_populates="transferts_sortants",
    )
    entrepot_destination = relationship(
        "Entrepot",
        foreign_keys=[id_entrepot_destination],
        back_populates="transferts_entrants",
    )
    mouvements = relationship("MouvementStock", back_populates="transfert")


class MouvementStock(Base):
    __tablename__ = "mouvement_stock"

    id_mouvement = Column(Integer, primary_key=True, index=True)
    type_mouvement = Column(SQLEnum(TypeMouvement), nullable=False)
    quantite = Column(Integer, nullable=False)
    date_mouvement = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    id_stock = Column(Integer, ForeignKey("stock.id_stock"), nullable=False)
    id_transfert = Column(Integer, ForeignKey("transfert_stock.id_transfert"), nullable=True)

    stock = relationship("Stock", back_populates="mouvements")
    transfert = relationship("TransfertStock", back_populates="mouvements")


class AlerteRupture(Base):
    __tablename__ = "alerte_rupture"

    id_alerte = Column(Integer, primary_key=True, index=True)
    niveau_risque = Column(SQLEnum(NiveauRisque), nullable=False)
    date_detection = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    jours_avant_rupture = Column(Integer, nullable=False)
    id_stock = Column(Integer, ForeignKey("stock.id_stock"), nullable=False)

    stock = relationship("Stock", back_populates="alertes")
