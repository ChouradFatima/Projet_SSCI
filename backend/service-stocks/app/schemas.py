from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field

from app.models import NiveauRisque, StatutTransfert, TypeMouvement


class ProduitBase(BaseModel):
    reference: str
    nom: str
    categorie: str
    prix: float = Field(gt=0)
    poids: float = Field(ge=0)
    volume: float = Field(ge=0)


class ProduitCreate(ProduitBase):
    pass


class ProduitResponse(ProduitBase):
    id_produit: int

    model_config = ConfigDict(from_attributes=True)


class EntrepotBase(BaseModel):
    nom_entrepot: str
    localisation: str
    capacite: int = Field(gt=0)
    latitude: float
    longitude: float


class EntrepotCreate(EntrepotBase):
    pass


class EntrepotResponse(EntrepotBase):
    id_entrepot: int

    model_config = ConfigDict(from_attributes=True)


class StockBase(BaseModel):
    quantite: int = Field(default=0, ge=0)
    quantite_reservee: int = Field(default=0, ge=0)
    stock_securite: int = Field(default=0, ge=0)
    seuil_reappro: int = Field(default=0, ge=0)


class StockCreate(StockBase):
    id_produit: int
    id_entrepot: int


class StockResponse(StockBase):
    id_stock: int
    id_produit: int
    id_entrepot: int
    quantite_disponible: int
    date_maj: datetime

    model_config = ConfigDict(from_attributes=True)


class MouvementStockResponse(BaseModel):
    id_mouvement: int
    type_mouvement: TypeMouvement
    quantite: int
    date_mouvement: datetime
    id_stock: int
    id_transfert: Optional[int] = None

    model_config = ConfigDict(from_attributes=True)


class ReservationRequest(BaseModel):
    id_produit: int
    id_entrepot: int
    quantite: int = Field(gt=0)


class AjustementRequest(BaseModel):
    id_produit: int
    id_entrepot: int
    quantite_comptee: int = Field(ge=0)


class MouvementEntreeSortieRequest(BaseModel):
    id_produit: int
    id_entrepot: int
    quantite: int = Field(gt=0)


class TransfertStockCreate(BaseModel):
    id_produit: int
    id_entrepot_source: int
    id_entrepot_destination: int
    quantite: int = Field(gt=0)


class TransfertStockResponse(BaseModel):
    id_transfert: int
    id_produit: int
    id_entrepot_source: int
    id_entrepot_destination: int
    quantite: int
    date_demande: datetime
    statut: StatutTransfert

    model_config = ConfigDict(from_attributes=True)


class AlerteRuptureResponse(BaseModel):
    id_alerte: int
    niveau_risque: NiveauRisque
    date_detection: datetime
    jours_avant_rupture: int
    id_stock: int

    model_config = ConfigDict(from_attributes=True)
