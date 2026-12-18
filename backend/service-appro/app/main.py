"""Point d'entrée FastAPI du service Approvisionnements."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import init_db
from app.routers import commandes_fournisseur, contrats, fournisseurs, optimisation


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    description="Fournisseurs, contrats, commandes fournisseur, réception de marchandise et calcul de réapprovisionnement.",
    version="0.1.0",
    lifespan=lifespan,
)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=False, allow_methods=["*"], allow_headers=["*"])

app.include_router(fournisseurs.router)
app.include_router(contrats.router)
app.include_router(commandes_fournisseur.router)
app.include_router(optimisation.router)


@app.get("/health", tags=["Système"])
def health():
    return {"status": "ok", "service": "service-appro"}
