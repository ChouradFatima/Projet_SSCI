from fastapi import FastAPI

from app.api.v1 import clients, commandes
from app.core.base_de_donnees import Base, moteur

Base.metadata.create_all(bind=moteur)

app = FastAPI(
    title="SmartSupply AI - Service Commandes",
    description="Microservice de gestion des clients et des commandes.",
    version="1.0.0",
)

app.include_router(clients.router)
app.include_router(commandes.router)


@app.get("/sante", tags=["Système"])
def verifier_sante():
    return {"statut": "ok", "service": "service-commandes"}
