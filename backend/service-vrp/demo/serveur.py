import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path
from threading import Lock

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from app.services.naive_solver import Commande, Vehicule, resoudre_naif
from app.services.ortools_solver import resoudre_ortools

RACINE = Path(__file__).resolve().parents[1]
verrou_tests = Lock()
app = FastAPI()


class CommandeDemo(BaseModel):
    id: int
    poids_kg: float = Field(gt=0)
    x: float = Field(ge=-10, le=10)
    y: float = Field(ge=-10, le=10)


class VehiculeDemo(BaseModel):
    id: int
    capacite_kg: float = Field(gt=0)
    cout_km: float = Field(ge=0)


class Demande(BaseModel):
    commandes: list[CommandeDemo] = Field(max_length=100)
    vehicules: list[VehiculeDemo] = Field(max_length=20)
    temps_s: int = Field(default=2, ge=1, le=10)


@app.get("/")
def page():
    return FileResponse(Path(__file__).with_name("index.html"))


@app.post("/comparer")
def comparer(demande: Demande):
    points = [(0.0, 0.0)] + [(c.x, c.y) for c in demande.commandes]
    distances = [
        [round((abs(x1 - x2) + abs(y1 - y2)) * 1000) for x2, y2 in points]
        for x1, y1 in points
    ]
    durees = [[metres * 90 // 1000 for metres in ligne] for ligne in distances]
    donnees = (
        [Commande(c.id, c.poids_kg) for c in demande.commandes],
        [Vehicule(v.id, v.capacite_kg, v.cout_km) for v in demande.vehicules],
        distances,
        durees,
    )
    return {
        "naive": executer(resoudre_naif, *donnees),
        "optimisee": executer(resoudre_ortools, *donnees, demande.temps_s),
    }


def executer(solver, *args):
    try:
        return {"tournees": solver(*args)}
    except ValueError as erreur:
        return {"erreur": str(erreur)}


@app.post("/tests/lancer")
def lancer_tests():
    # conftest.py force SQLite en mémoire : la base PostgreSQL n'est jamais touchée.
    if not verrou_tests.acquire(blocking=False):
        raise HTTPException(409, "Les tests sont déjà en cours.")
    try:
        with tempfile.TemporaryDirectory() as dossier:
            rapport = Path(dossier) / "rapport.xml"
            try:
                processus = subprocess.run(
                    [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", f"--junitxml={rapport}"],
                    cwd=RACINE, capture_output=True, text=True, timeout=120,
                )
            except subprocess.TimeoutExpired:
                raise HTTPException(504, "Les tests ont dépassé 120 secondes.")
            if not rapport.exists():
                raise HTTPException(500, (processus.stdout + processus.stderr)[-2000:])
            return [lire_cas(cas) for cas in ET.parse(rapport).getroot().iter("testcase")]
    finally:
        verrou_tests.release()


def lire_cas(cas: ET.Element) -> dict:
    probleme = next((e for e in (cas.find("failure"), cas.find("error")) if e is not None), None)
    ignore = cas.find("skipped") is not None
    return {
        "fichier": cas.get("classname", "").split(".")[-1] + ".py",
        "nom": cas.get("name", ""),
        "duree_s": float(cas.get("time", 0)),
        "statut": "echec" if probleme is not None else "ignore" if ignore else "reussi",
        "message": (probleme.text or probleme.get("message") or "")[:1500] if probleme is not None else "",
    }
