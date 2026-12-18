from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict

from app.enums.statut_commande import StatutCommande


class HistoriqueStatutReponse(BaseModel):
    id_historique: int
    id_commande: int
    ancien_statut: Optional[StatutCommande] = None
    nouveau_statut: StatutCommande
    date_changement: datetime
    id_utilisateur: Optional[int] = None

    model_config = ConfigDict(from_attributes=True)
