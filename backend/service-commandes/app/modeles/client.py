from sqlalchemy import Column, Integer, String
from sqlalchemy.orm import relationship

from app.core.base_de_donnees import Base


class Client(Base):
    __tablename__ = "client"

    id_client = Column(Integer, primary_key=True, index=True, autoincrement=True)
    nom = Column(String(100), nullable=False)
    region = Column(String(100), nullable=True)
    adresse = Column(String(255), nullable=True)
    segment = Column(String(50), nullable=True)
    telephone = Column(String(20), nullable=True)
    email = Column(String(100), unique=True, nullable=True, index=True)
    # Référence externe vers service-authentification (sans FK)
    id_commercial = Column(Integer, nullable=True)

    commandes = relationship("CommandeClient", back_populates="client")
