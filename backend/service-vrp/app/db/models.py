"""Modèles SQLAlchemy : SimulationVRP, Tournee, EtapeTournee, Indicateurs.

Reflète le MLD du schéma `vrp`. Les références vers les autres services
(id_entrepot, id_vehicule, id_commande) sont de simples entiers, sans clé étrangère.
"""

from datetime import datetime

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from app.db.database import Base

TYPES_TOURNEE = ("INITIALE", "OPTIMISEE")


class SimulationVRP(Base):
    __tablename__ = "simulation_vrp"
    __table_args__ = (
        CheckConstraint("statut IN ('EN_COURS','TERMINEE','ECHOUEE')", name="ck_simulation_statut"),
    )

    id_simulation_vrp = Column(Integer, primary_key=True, autoincrement=True)
    date_simulation = Column(DateTime, nullable=False, default=datetime.now)
    statut = Column(String(20), nullable=False, default="EN_COURS")
    id_entrepot = Column(Integer, nullable=False)  # référence externe (stocks.entrepot)

    tournees = relationship("Tournee", back_populates="simulation", cascade="all, delete-orphan")
    indicateurs = relationship("Indicateurs", back_populates="simulation", cascade="all, delete-orphan")
    commandes = relationship("SimulationCommande", back_populates="simulation", cascade="all, delete-orphan")
    matrice = relationship(
        "MatriceDistanceTemps", back_populates="simulation", uselist=False, cascade="all, delete-orphan"
    )


class SimulationCommande(Base):
    __tablename__ = "simulation_commande"

    id_simulation_vrp = Column(
        Integer, ForeignKey("simulation_vrp.id_simulation_vrp", ondelete="CASCADE"), primary_key=True
    )
    id_commande = Column(Integer, primary_key=True)  # référence externe (commandes.commande_client)

    simulation = relationship("SimulationVRP", back_populates="commandes")


class MatriceDistanceTemps(Base):
    __tablename__ = "matrice_distance_temps"

    id_matrice = Column(Integer, primary_key=True, autoincrement=True)
    source = Column(String(20), nullable=False, default="OSRM")  # OSRM ou HAVERSINE
    date_calcul = Column(DateTime, nullable=False, default=datetime.now)
    distances = Column(JSON, nullable=False)  # km, ordre = noeuds
    durees = Column(JSON, nullable=False)  # minutes, ordre = noeuds
    # Noeuds de la matrice : dépôt en premier, puis les commandes (id + coordonnées).
    noeuds = Column(JSON, nullable=False)
    id_simulation_vrp = Column(
        Integer, ForeignKey("simulation_vrp.id_simulation_vrp", ondelete="CASCADE"), nullable=False, unique=True
    )

    simulation = relationship("SimulationVRP", back_populates="matrice")


class Indicateurs(Base):
    __tablename__ = "indicateurs"
    __table_args__ = (
        UniqueConstraint("id_simulation_vrp", "type_tournee", name="uq_indicateurs_simulation_type"),
        CheckConstraint("type_tournee IN ('INITIALE','OPTIMISEE')", name="ck_indicateurs_type"),
        CheckConstraint("taux_respect_fenetres BETWEEN 0 AND 100", name="ck_indicateurs_taux"),
    )

    id_indicateurs = Column(Integer, primary_key=True, autoincrement=True)
    type_tournee = Column(String(20), nullable=False)
    distance_totale = Column(Numeric(10, 2))
    cout_total = Column(Numeric(12, 2))
    nb_vehicules = Column(Integer)
    respect_capacites = Column(Boolean)
    taux_respect_fenetres = Column(Numeric(5, 2))
    id_simulation_vrp = Column(
        Integer, ForeignKey("simulation_vrp.id_simulation_vrp", ondelete="CASCADE"), nullable=False
    )

    simulation = relationship("SimulationVRP", back_populates="indicateurs")


class Tournee(Base):
    __tablename__ = "tournee"
    __table_args__ = (
        CheckConstraint("type_tournee IN ('INITIALE','OPTIMISEE')", name="ck_tournee_type"),
    )

    id_tournee = Column(Integer, primary_key=True, autoincrement=True)
    type_tournee = Column(String(20), nullable=False)
    heure_depart = Column(DateTime)
    charge_totale = Column(Numeric(10, 2))
    distance_totale = Column(Numeric(10, 2))
    duree_totale_min = Column(Integer)
    cout_total = Column(Numeric(12, 2))
    id_simulation_vrp = Column(
        Integer, ForeignKey("simulation_vrp.id_simulation_vrp", ondelete="CASCADE"), nullable=False
    )
    id_vehicule = Column(Integer, nullable=False)  # référence externe (livraisons.vehicule)

    simulation = relationship("SimulationVRP", back_populates="tournees")
    etapes = relationship(
        "EtapeTournee",
        back_populates="tournee",
        cascade="all, delete-orphan",
        order_by="EtapeTournee.ordre_passage",
    )


class EtapeTournee(Base):
    __tablename__ = "etape_tournee"
    __table_args__ = (
        UniqueConstraint("id_tournee", "ordre_passage", name="uq_etape_tournee_ordre"),
        CheckConstraint("ordre_passage > 0", name="ck_etape_ordre"),
    )

    id_etape_tournee = Column(Integer, primary_key=True, autoincrement=True)
    ordre_passage = Column(Integer, nullable=False)
    heure_arrivee = Column(DateTime)
    respecte_fenetre = Column(Boolean)
    id_tournee = Column(Integer, ForeignKey("tournee.id_tournee", ondelete="CASCADE"), nullable=False)
    id_commande = Column(Integer, nullable=False)  # référence externe (commandes.commande_client)

    tournee = relationship("Tournee", back_populates="etapes")
