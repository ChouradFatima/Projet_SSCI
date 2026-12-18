from sqlalchemy import CheckConstraint, Column, DateTime, ForeignKey, Integer, Numeric, String, func
from sqlalchemy.orm import relationship

from app.core.base_de_donnees import Base
from app.enums.statut_commande import StatutCommande


class CommandeClient(Base):
    __tablename__ = "commande_client"
    __table_args__ = (
        CheckConstraint(
            "statut IN ('EN_ATTENTE', 'CONFIRMEE', 'EN_PREPARATION', 'EXPEDIEE', 'LIVREE', 'ANNULEE')",
            name="ck_commande_client_statut",
        ),
    )

    id_commande = Column(Integer, primary_key=True, index=True, autoincrement=True)
    id_client = Column(Integer, ForeignKey("client.id_client"), nullable=False, index=True)
    date_commande = Column(DateTime, nullable=False, server_default=func.now())
    statut = Column(String(20), nullable=False, default=StatutCommande.EN_ATTENTE.value)
    montant_total = Column(Numeric(12, 2), nullable=False, default=0.00)

    client = relationship("Client", back_populates="commandes")
    lignes = relationship(
        "LigneCommande",
        back_populates="commande",
        cascade="all, delete-orphan",
        order_by="LigneCommande.id_ligne",
    )
    historiques = relationship(
        "HistoriqueStatut",
        back_populates="commande",
        cascade="all, delete-orphan",
        order_by="HistoriqueStatut.id_historique",
    )
