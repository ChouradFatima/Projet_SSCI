from sqlalchemy import CheckConstraint, Column, ForeignKey, Integer, Numeric
from sqlalchemy.orm import relationship

from app.core.base_de_donnees import Base


class LigneCommande(Base):
    __tablename__ = "ligne_commande"
    __table_args__ = (
        CheckConstraint("quantite > 0", name="ck_ligne_commande_quantite_positive"),
        CheckConstraint("prix_unitaire >= 0", name="ck_ligne_commande_prix_positif"),
    )

    id_ligne = Column(Integer, primary_key=True, index=True, autoincrement=True)
    id_commande = Column(Integer, ForeignKey("commande_client.id_commande"), nullable=False, index=True)
    # Référence externe vers service-stocks (sans FK)
    id_produit = Column(Integer, nullable=False, index=True)
    quantite = Column(Integer, nullable=False)
    prix_unitaire = Column(Numeric(12, 2), nullable=False)

    commande = relationship("CommandeClient", back_populates="lignes")
