# service-vrp

Service d'optimisation de tournées de véhicules (VRP) : API FastAPI, persistance PostgreSQL, calcul de distances via OSRM (fallback Haversine) et optimisation avec OR-Tools.

## Installation

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

## Lancement

```bash
uvicorn app.main:app --reload
```

## Tests

```bash
pytest
```
