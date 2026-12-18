# service-vrp

Service d'optimisation de tournées de véhicules (VRP) : API FastAPI, persistance PostgreSQL, calcul de distances via OSRM (fallback Haversine) et optimisation avec OR-Tools.

## Installation

```bash
python -m venv .venv
source .venv/bin/activate   # Windows : .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env        # sans .env : SQLite local (vrp.db)
```

## Partie « Données & distances »

- **Tables** (`app/db/models.py`) : `simulation_vrp`, `simulation_commande`, `matrice_distance_temps`, `indicateurs`, `tournee`, `etape_tournee`, selon le MLD du schéma `vrp`. Les identifiants d'entrepôt, de véhicule et de commande sont des références vers les autres services (pas de clé étrangère). `init_db()` (`app/db/database.py`) crée le schéma et les tables.
- **Données de test** (`app/db/seed.py`) : `donnees_demo()` renvoie un dépôt, 12 commandes (fenêtres horaires, une urgente) et 4 véhicules autour de Casablanca.
- **Sélection des commandes** (`app/services/selection_service.py`) : garde les véhicules disponibles et les commandes transportables (celles plus lourdes que le plus gros véhicule sont rejetées, les doublons ignorés).
- **Matrice distances/temps** (`app/services/distance_service.py`) : OSRM si `OSRM_URL` est joignable, sinon Haversine ; renvoie aussi la source utilisée (`OSRM` ou `HAVERSINE`).

## Tests

```bash
pytest tests/test_data_distances.py
```
