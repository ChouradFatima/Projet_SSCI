from decimal import Decimal
from pydantic import BaseModel, ConfigDict, Field


class LigneCommandeBase(BaseModel):
    id_produit: int
    quantite: int = Field(..., gt=0, description="La quantité doit être strictement positive")
    prix_unitaire: Decimal = Field(..., ge=0, decimal_places=2)


class LigneCommandeCreation(LigneCommandeBase):
    pass


class LigneCommandeReponse(LigneCommandeBase):
    id_ligne: int
    id_commande: int

    model_config = ConfigDict(from_attributes=True)
