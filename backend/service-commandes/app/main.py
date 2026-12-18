from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.api.v1 import clients, commandes
from app.core.base_de_donnees import Base, moteur
from app.services.client_stocks import ErreurServiceStocks


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Création des tables au démarrage (et non plus à l'import du module).
    Base.metadata.create_all(bind=moteur)
    yield


app = FastAPI(
    title="SmartSupply AI - Service Commandes",
    description="Microservice de gestion des clients et des commandes.",
    version="1.0.0",
    lifespan=lifespan,
)


@app.exception_handler(ErreurServiceStocks)
async def gerer_erreur_stocks(request: Request, exc: ErreurServiceStocks):
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})


app.include_router(clients.router)
app.include_router(commandes.router)


@app.get("/sante", tags=["Système"])
def verifier_sante():
    return {"statut": "ok", "service": "service-commandes"}
