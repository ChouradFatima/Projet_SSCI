"""Modèles SQLAlchemy : schéma `approvisionnements` (fournisseurs, contrats, commandes fournisseur).

id_produit, id_entrepot et id_responsable_achats référencent d'autres services : ce sont de
simples entiers, sans clé étrangère.
"""

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    Date,
    ForeignKey,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from app.database import Base

STATUTS_FOURNISSEUR = ("ACTIF", "SUSPENDU", "INACTIF")
STATUTS_COMMANDE = ("BROUILLON", "ENVOYEE", "CONFIRMEE", "REFUSEE", "EXPEDIEE", "EN_RETARD", "LIVREE", "ANNULEE")


class Fournisseur(Base):
    __tablename__ = "fournisseur"
    __table_args__ = (
        CheckConstraint("delai_livraison_jours >= 0", name="ck_fournisseur_delai"),
        CheckConstraint("fiabilite BETWEEN 0 AND 100", name="ck_fournisseur_fiabilite"),
        CheckConstraint("statut IN ('ACTIF','SUSPENDU','INACTIF')", name="ck_fournisseur_statut"),
    )

    id_fournisseur = Column(Integer, primary_key=True, autoincrement=True)
    ice = Column(String(15), nullable=False, unique=True)
    nom = Column(String(150), nullable=False)
    email = Column(String(150))
    telephone = Column(String(20))
    adresse = Column(String(255))
    ville = Column(String(100))
    region = Column(String(100))
    delai_livraison_jours = Column(Integer)
    conditions_paiement = Column(String(255))
    fiabilite = Column(Numeric(5, 2))
    statut = Column(String(20), nullable=False, default="ACTIF")

    contrats = relationship("Contrat", back_populates="fournisseur")
    commandes = relationship("CommandeFournisseur", back_populates="fournisseur")
    produits = relationship("ProduitFournisseur", back_populates="fournisseur", cascade="all, delete-orphan")


class Contrat(Base):
    __tablename__ = "contrat"
    __table_args__ = (CheckConstraint("date_fin >= date_debut", name="ck_contrat_dates"),)

    id_contrat = Column(Integer, primary_key=True, autoincrement=True)
    reference = Column(String(50), nullable=False, unique=True)
    objet = Column(String(255), nullable=False)
    date_signature = Column(Date)
    lieu_signature = Column(String(100))
    devise = Column(String(3), nullable=False, default="MAD")
    signataire_fournisseur = Column(String(150))
    signataire_societe = Column(String(150))
    date_debut = Column(Date, nullable=False)
    date_fin = Column(Date, nullable=False)
    delai_paiement_jours = Column(Integer, nullable=False, default=30)
    conditions_paiement = Column(String(255))
    chemin_document_pdf = Column(String(255))
    id_fournisseur = Column(Integer, ForeignKey("fournisseur.id_fournisseur"), nullable=False)

    fournisseur = relationship("Fournisseur", back_populates="contrats")


class ProduitFournisseur(Base):
    __tablename__ = "produit_fournisseur"
    __table_args__ = (UniqueConstraint("id_fournisseur", "id_produit", name="uq_produit_fournisseur"),)

    id_produit_fournisseur = Column(Integer, primary_key=True, autoincrement=True)
    prix_achat = Column(Numeric(12, 2), nullable=False)
    delai_approvisionnement_jours = Column(Integer)
    reference_fournisseur = Column(String(100))
    quantite_min_commande = Column(Integer, nullable=False, default=1)
    disponible = Column(Boolean, nullable=False, default=True)
    id_fournisseur = Column(Integer, ForeignKey("fournisseur.id_fournisseur", ondelete="CASCADE"), nullable=False)
    id_produit = Column(Integer, nullable=False)  # référence externe (stocks.produit)

    fournisseur = relationship("Fournisseur", back_populates="produits")


class CommandeFournisseur(Base):
    __tablename__ = "commande_fournisseur"
    __table_args__ = (
        CheckConstraint(
            "statut IN ('BROUILLON','ENVOYEE','CONFIRMEE','REFUSEE','EXPEDIEE','EN_RETARD','LIVREE','ANNULEE')",
            name="ck_cf_statut",
        ),
        CheckConstraint("date_livraison_prevue IS NULL OR date_livraison_prevue >= date_commande", name="ck_cf_dates"),
    )

    id_commande_fournisseur = Column(Integer, primary_key=True, autoincrement=True)
    numero = Column(String(50), nullable=False, unique=True)
    date_commande = Column(Date, nullable=False)
    date_livraison_prevue = Column(Date)
    statut = Column(String(20), nullable=False, default="BROUILLON")
    id_fournisseur = Column(Integer, ForeignKey("fournisseur.id_fournisseur"), nullable=False)
    id_entrepot = Column(Integer, nullable=False)  # référence externe (stocks.entrepot)
    id_responsable_achats = Column(Integer, nullable=False)  # référence externe (authentification.utilisateur)

    fournisseur = relationship("Fournisseur", back_populates="commandes")
    lignes = relationship(
        "LigneCommandeFournisseur",
        back_populates="commande",
        cascade="all, delete-orphan",
        order_by="LigneCommandeFournisseur.id_ligne",
    )


class LigneCommandeFournisseur(Base):
    __tablename__ = "ligne_commande_fournisseur"
    __table_args__ = (
        CheckConstraint("quantite_commandee > 0", name="ck_lcf_qte"),
        CheckConstraint("quantite_recue >= 0", name="ck_lcf_recue_pos"),
        CheckConstraint("prix_unitaire >= 0", name="ck_lcf_prix"),
        CheckConstraint("quantite_recue <= quantite_commandee", name="ck_ligne_recue"),
    )

    id_ligne = Column(Integer, primary_key=True, autoincrement=True)
    quantite_commandee = Column(Integer, nullable=False)
    quantite_recue = Column(Integer, nullable=False, default=0)
    prix_unitaire = Column(Numeric(12, 2), nullable=False)
    id_commande_fournisseur = Column(
        Integer, ForeignKey("commande_fournisseur.id_commande_fournisseur", ondelete="CASCADE"), nullable=False
    )
    id_produit = Column(Integer, nullable=False)  # référence externe (stocks.produit)

    commande = relationship("CommandeFournisseur", back_populates="lignes")
