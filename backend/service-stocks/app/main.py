from contextlib import asynccontextmanager
from typing import List, Optional

from fastapi import APIRouter, Depends, FastAPI, status
from sqlalchemy.orm import Session

from app import services
from app.config import settings
from app.database import Base, engine, get_db
from app.schemas import (
    AjustementRequest,
    EntrepotCreate,
    EntrepotResponse,
    MouvementEntreeSortieRequest,
    MouvementStockResponse,
    ProduitCreate,
    ProduitResponse,
    ReservationRequest,
    StockCreate,
    StockResponse,
    TransfertStockCreate,
    TransfertStockResponse,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    lifespan=lifespan,
)

router = APIRouter(prefix="/api/stock", tags=["Stocks"])


@app.get("/health", tags=["Système"])
def health_check():
    return {"status": "ok", "service": "service-stocks"}


@router.post(
    "/produits",
    response_model=ProduitResponse,
    status_code=status.HTTP_201_CREATED,
)
def creer_produit(data: ProduitCreate, db: Session = Depends(get_db)):
    return services.create_produit(db, data)


@router.get("/produits", response_model=List[ProduitResponse])
def lister_produits(db: Session = Depends(get_db)):
    return services.get_produits(db)


@router.post(
    "/entrepots",
    response_model=EntrepotResponse,
    status_code=status.HTTP_201_CREATED,
)
def creer_entrepot(data: EntrepotCreate, db: Session = Depends(get_db)):
    return services.create_entrepot(db, data)


@router.get("/entrepots", response_model=List[EntrepotResponse])
def lister_entrepots(db: Session = Depends(get_db)):
    return services.get_entrepots(db)


@router.post(
    "",
    response_model=StockResponse,
    status_code=status.HTTP_201_CREATED,
)
def creer_stock(data: StockCreate, db: Session = Depends(get_db)):
    return services.create_stock(db, data)


@router.get("", response_model=List[StockResponse])
def lister_stocks(
    id_produit: Optional[int] = None,
    id_entrepot: Optional[int] = None,
    db: Session = Depends(get_db),
):
    return services.get_stocks(db, id_produit=id_produit, id_entrepot=id_entrepot)


@router.get("/mouvements", response_model=List[MouvementStockResponse])
def lister_mouvements(
    id_stock: Optional[int] = None,
    db: Session = Depends(get_db),
):
    return services.get_mouvements(db, id_stock=id_stock)


@router.post("/reserve", response_model=StockResponse)
def reserver_stock(req: ReservationRequest, db: Session = Depends(get_db)):
    return services.reserver_stock(db, req)


@router.post("/release", response_model=StockResponse)
def liberer_stock(req: ReservationRequest, db: Session = Depends(get_db)):
    return services.liberer_stock(db, req)


@router.post("/in", response_model=StockResponse)
def entree_stock(req: MouvementEntreeSortieRequest, db: Session = Depends(get_db)):
    return services.entree_stock(db, req)


@router.post("/out", response_model=StockResponse)
def sortie_stock(req: MouvementEntreeSortieRequest, db: Session = Depends(get_db)):
    return services.sortie_stock(db, req)


@router.post(
    "/transfers",
    response_model=TransfertStockResponse,
    status_code=status.HTTP_201_CREATED,
)
def transferer_stock(req: TransfertStockCreate, db: Session = Depends(get_db)):
    return services.transferer_stock(db, req)


@router.post("/adjustments", response_model=StockResponse)
def ajuster_stock(req: AjustementRequest, db: Session = Depends(get_db)):
    return services.ajuster_stock(db, req)


app.include_router(router)
