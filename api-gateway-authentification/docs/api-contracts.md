# Contrats d'API

Document à valider par les 3 personnes (et les autres équipes) avant le développement parallèle.

## Règles générales

- Préfixe : `/api`
- Format : JSON, UTF-8
- Authentification : en-tête `Authorization: Bearer <token>`
- Identifiants : entiers ou UUID (à décider, puis rester cohérent)
- Dates : format ISO 8601 (`2026-12-17T10:30:00Z`)

## Format d'erreur standard

```json
{ "code": 403, "message": "Accès refusé pour ce rôle" }
```

| Code | Signification |
|---|---|
| 400 | Requête invalide |
| 401 | Token absent, invalide ou expiré |
| 403 | Rôle non autorisé |
| 404 | Ressource ou route introuvable |
| 422 | Erreur de validation des données |
| 500 | Erreur interne |
| 502 | Réponse invalide du service cible |
| 503 | Service cible indisponible |
| 504 | Délai dépassé |

## Authentification

### POST /api/auth/login (public)

Requête :
```json
{ "email": "utilisateur@exemple.com", "mot_de_passe": "********" }
```

Réponse `200` :
```json
{ "access_token": "<jwt>", "token_type": "bearer", "expires_in": 3600 }
```

Erreur `401` : `{ "code": 401, "message": "Identifiants invalides" }`

## Routes exposées par la Gateway

| Méthode | Route | Service cible |
|---|---|---|
| POST | /api/auth/login | Auth |
| GET | /api/products | Stocks |
| GET | /api/inventory | Stocks |
| GET | /api/orders | Commandes |
| POST | /api/orders | Commandes |
| POST | /api/optimization/routes | VRP |
| POST | /api/optimization/replenishment | Appro |
| POST | /api/forecast/demand | IA |
| POST | /api/rag/ask | IA |
| POST | /api/agents/run | IA |
| GET | /api/finance/cashflow | Finance |
| POST | /api/finance/simulate | Finance |

## Comportement de la Gateway

- Les en-têtes et le corps sont transmis tels quels au service cible.
- Après validation du JWT, la Gateway peut ajouter les en-têtes `X-User-Id` et `X-User-Role` pour les services (à confirmer).
- Toute erreur est renvoyée au format standard ci-dessus.
