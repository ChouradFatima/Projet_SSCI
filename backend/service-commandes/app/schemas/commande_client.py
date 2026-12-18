from datetime import datetime
from decimal import Decimal
from typing import List, Optional
from pydantic import BaseModel, ConfigDict, Field

from app.enums.statut_commande import StatutCommande
from app.schemas.historique_statut import HistoriqueStatutReponse
from app.schemas.ligne_commande import LigneCommandeCreation, LigneCommandeReponse


class CommandeCreation(BaseModel):
    id_client: int
    lignes: List[LigneCommandeCreation] = Field(..., min_length=1, description="Au moins une ligne de commande est requise")
    id_utilisateur: Optional[int] = None


class CommandeModification(BaseModel):
    """Modification d'une commande EN_ATTENTE. Si `lignes` est fourni, il remplace toutes les lignes."""

    id_client: Optional[int] = None
    lignes: Optional[List[LigneCommandeCreation]] = Field(None, min_length=1)


class ChangementStatut(BaseModel):
    nouveau_statut: StatutCommande
    id_utilisateur: Optional[int] = None


class CommandeReponse(BaseModel):
    id_commande: int
    id_client: int
    date_commande: datetime
    statut: StatutCommande
    montant_total: Decimal
    lignes: List[LigneCommandeReponse] = []
    historiques: List[HistoriqueStatutReponse] = []

    model_config = ConfigDict(from_attributes=True)
