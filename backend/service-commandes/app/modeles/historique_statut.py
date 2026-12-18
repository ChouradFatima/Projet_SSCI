from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, func
from sqlalchemy.orm import relationship

from app.core.base_de_donnees import Base


class HistoriqueStatut(Base):
    __tablename__ = "historique_statut"

    id_historique = Column(Integer, primary_key=True, index=True, autoincrement=True)
    id_commande = Column(Integer, ForeignKey("commande_client.id_commande"), nullable=False, index=True)
    ancien_statut = Column(String(20), nullable=True)
    nouveau_statut = Column(String(20), nullable=False)
    date_changement = Column(DateTime, nullable=False, server_default=func.now())
    # Référence externe vers service-authentification (sans FK)
    id_utilisateur = Column(Integer, nullable=True)

    commande = relationship("CommandeClient", back_populates="historiques")
