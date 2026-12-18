from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field


class LigneCommandeBase(BaseModel):
    id_produit: int
    quantite: int = Field(..., gt=0, description="La quantité doit être strictement positive")
    prix_unitaire: Decimal = Field(..., ge=0, decimal_places=2)


class LigneCommandeCreation(LigneCommandeBase):
    pass


class LigneCommandeModification(BaseModel):
    id_produit: Optional[int] = None
    quantite: Optional[int] = Field(None, gt=0)
    prix_unitaire: Optional[Decimal] = Field(None, ge=0, decimal_places=2)


class LigneCommandeReponse(LigneCommandeBase):
    id_ligne: int
    id_commande: int

    model_config = ConfigDict(from_attributes=True)
