"""Point d'entrée FastAPI + CORS."""

import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.vrp_routes import router as vrp_router

# Origines autorisées (frontend React) : surchargeable via CORS_ORIGINS="a,b,c"
_DEFAULT_ORIGINS = "http://localhost:3000,http://localhost:5173"
ALLOWED_ORIGINS = [
    o.strip() for o in os.getenv("CORS_ORIGINS", _DEFAULT_ORIGINS).split(",") if o.strip()
]

app = FastAPI(
    title="service-vrp",
    description="Optimisation de tournées de véhicules (naïve vs OR-Tools)",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(vrp_router)


@app.get("/health", tags=["health"])
def health():
    return {"status": "ok", "service": "service-vrp"}
