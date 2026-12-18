# service-vrp

Service d'optimisation de tournées de véhicules (VRP) : API FastAPI, persistance PostgreSQL, calcul de distances via OSRM (fallback Haversine) et optimisation avec OR-Tools.

Pour chaque simulation, le service calcule une **tournée naïve** (commandes dans l'ordre de réception, véhicules remplis un par un) et une **tournée optimisée** (OR-Tools : capacité des camions, coût au km), enregistre les deux et compare distance, coût, nombre de véhicules, respect des capacités et des fenêtres horaires.

## Installation

```bash
python -m venv .venv
source .venv/bin/activate   # Windows : .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env        # sans .env : SQLite local (vrp.db)
```

## Lancement

```bash
uvicorn app.main:app --reload
```

Documentation Swagger : http://localhost:8000/docs

Essai rapide : `POST /api/vrp/seed` lance une simulation de démonstration (Casablanca, 12 commandes, 4 véhicules).

## Endpoints

| Méthode | Route | Rôle |
|---|---|---|
| POST | `/api/optimization/routes` | Contrat d'API commun : commandes + véhicules en entrée, tournées en sortie |
| POST | `/api/vrp/optimiser` | Même chose (route du service) |
| GET | `/api/vrp/simulations` | Historique des simulations |
| GET | `/api/vrp/simulations/{id}` | Détail : tournées naïve et optimisée, indicateurs, gains |
| GET | `/api/vrp/simulations/{id}/carte` | Dépôt, arrêts et tracés (Leaflet) |
| GET | `/api/vrp/simulations/{id}/indicateurs` | Indicateurs et gains |
| GET | `/api/vrp/tournees/{id}` | Feuille de route d'un camion |
| POST | `/api/vrp/seed` | Simulation de démonstration (dev/test) |
| DELETE | `/api/vrp/simulations/{id}` | Supprime une simulation |

### Exemple d'entrée

```json
{
  "depot": {"id_entrepot": 1, "latitude": 33.5731, "longitude": -7.5898},
  "commandes": [
    {"id_commande": 101, "poids_total": 120, "latitude": 33.589, "longitude": -7.603,
     "debut_fenetre": "2026-01-10T08:00:00", "fin_fenetre": "2026-01-10T12:00:00", "urgente": false}
  ],
  "vehicules": [{"id_vehicule": 1, "capacite": 500, "cout_km": 1.2, "disponible": true}],
  "heure_depart": "2026-01-10T08:00:00"
}
```

## Données

Les tables suivent le MLD du schéma `vrp` : `simulation_vrp`, `simulation_commande`, `matrice_distance_temps`, `indicateurs`, `tournee`, `etape_tournee`. Les identifiants d'entrepôt, de véhicule et de commande sont des références vers les services Stocks, Livraisons et Commandes (pas de clé étrangère).

Le service reçoit les commandes, véhicules et dépôt dans la requête (coordonnées GPS, poids, fenêtres horaires). La matrice conserve la liste de ses noeuds (`noeuds`) pour pouvoir redessiner la carte.

## Limites actuelles

- Les fenêtres horaires sont **évaluées** (attente à l'ouverture, taux de respect) mais ne sont pas encore une contrainte du solveur (prévu au Sprint 3).
- Le champ `urgente` augmente la pénalité d'une commande non livrée, sans fixer de priorité de passage.

## Tests

```bash
pytest
```
