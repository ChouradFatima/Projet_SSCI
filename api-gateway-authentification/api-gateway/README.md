# API Gateway

Point d'entrée unique de la plateforme. Il reçoit toutes les requêtes `/api/...`, vérifie le JWT, contrôle le rôle, puis redirige vers le bon microservice.

## Responsables

- **Personne 1** : routage, proxy, erreurs JSON (`app/routes/`, `app/errors/`, `app/schemas/`)
- **Personne 2** : JWT et RBAC (`app/security/`)

## Fonctionnement

1. La requête arrive sur la Gateway.
2. Si la route est publique (ex. `/api/auth/login`), elle est transmise directement.
3. Sinon : vérification de la signature et de l'expiration du JWT (`401` en cas d'échec).
4. Vérification du rôle par rapport à la matrice `docs/rbac-matrix.md` (`403` si refusé).
5. Transfert vers le service cible et renvoi de la réponse.

## Table de routage

| Préfixe | Service cible |
|---|---|
| `/api/auth` | Auth |
| `/api/orders` | Commandes |
| `/api/products`, `/api/inventory` | Stocks |
| `/api/optimization/replenishment` | Appro |
| `/api/optimization/routes` | VRP |
| `/api/finance` | Finance |
| `/api/forecast`, `/api/rag`, `/api/agents` | IA |

## Format des erreurs

```json
{ "code": 401, "message": "Token expiré" }
```

Codes utilisés : `400`, `401`, `403`, `404`, `422`, `500`, `502` (réponse invalide du service), `503` (service indisponible), `504` (timeout).

## Variables d'environnement

Voir `.env.example` à la racine : URLs des services, secret ou clé JWT, algorithme, timeout.

## Lancement local

```bash
cd api-gateway
python -m venv .venv
source .venv/bin/activate      # Windows : .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

## Tests

```bash
pytest
```
