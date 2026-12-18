"""Calcul du réapprovisionnement : stock de sécurité, seuil, quantité économique."""

from fastapi import APIRouter

from app.schemas import ReapproRequest, ReapproResponse
from app.services import reappro

router = APIRouter(prefix="/api/optimization", tags=["Optimisation"])


@router.post("/replenishment", response_model=ReapproResponse)
def calculer_reapprovisionnement(req: ReapproRequest):
    """Pour chaque produit : stock de sécurité, seuil de réappro, QEC, et quantité à commander."""
    return ReapproResponse(resultats=[reappro.calculer(p, req.jours_par_an) for p in req.produits])
