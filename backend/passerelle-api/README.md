# passerelle-api

API Gateway du projet SSCI. Point d'entrée unique : le frontend n'appelle que cette passerelle (`http://localhost:8000/api/...`). Elle vérifie le token et le rôle, transmet la requête au bon service et uniformise les erreurs.

## Responsables

| Personne | Tâche | Dossiers |
|---|---|---|
| Personne 1 | Routage vers les 7 microservices, erreurs HTTP uniformes en JSON | `app/routes/`, `app/errors/`, `app/schemas/` |
| Personne 2 | Middleware JWT (signature, expiration) et contrôle des rôles (RBAC) | `app/security/` |

`app/main.py` et `app/config.py` sont modifiés par les deux : toujours faire un `git pull` avant d'y toucher.

## Fonctionnement

1. La requête arrive sur la passerelle.
2. Route publique (`/api/auth/login`...) → transmise directement.
3. Sinon : vérification du JWT (absent, invalide ou expiré → `401`), puis du rôle (non autorisé → `403`).
4. La passerelle ajoute `X-User-Id` et `X-User-Role`, puis transmet au service cible.
5. La réponse du service est renvoyée au frontend.

## Table de routage

| Préfixe | Service | Variable d'environnement | Port |
|---|---|---|---|
| `/api/auth`, `/api/users`, `/api/roles` | service-authentification | `AUTH_SERVICE_URL` | 8001 |
| `/api/customers`, `/api/orders` | service-commandes | `COMMANDES_SERVICE_URL` | 8002 |
| `/api/products`, `/api/warehouses`, `/api/inventory`, `/api/stock-movements` | service-stocks | `STOCKS_SERVICE_URL` | 8003 |
| `/api/suppliers`, `/api/supplier-contracts`, `/api/purchase-orders` | service-achat (Appro) | `ACHAT_SERVICE_URL` | 8004 |
| `/api/vehicles`, `/api/deliveries` | service-livraisons | `LIVRAISONS_SERVICE_URL` | 8005 |
| `/api/optimization` | service-vrp | `VRP_SERVICE_URL` | 8006 |
| `/api/invoices`, `/api/payments`, `/api/finance` | service-finance | `FINANCE_SERVICE_URL` | 8007 |
| `/api/forecast`, `/api/rag`, `/api/agents` | service-ia | `IA_SERVICE_URL` | 8008 |

Ces valeurs sont à confirmer avec les autres équipes. Les préfixes viennent de `docs/contrats-api/`.

## Format des erreurs

Toutes les erreurs, y compris celles renvoyées par les autres services, sont converties en :

```json
{ "code": 404, "message": "Route introuvable" }
```

| Code | Cas |
|---|---|
| 401 | Token absent, invalide ou expiré |
| 403 | Rôle non autorisé |
| 404 | Préfixe inconnu |
| 422 | Données invalides |
| 500 | Erreur interne de la passerelle |
| 502 | Réponse invalide d'un service |
| 503 | Service injoignable |
| 504 | Service trop lent (timeout) |

## Structure

```
app/
├── main.py            # création de l'application FastAPI
├── config.py          # lecture du fichier .env
├── routes/            # Personne 1
│   ├── registry.py    # table préfixe → service
│   └── proxy.py       # transmission des requêtes
├── errors/            # Personne 1
│   └── handlers.py    # conversion des erreurs en {code, message}
├── schemas/
│   └── error.py       # modèle de l'erreur
└── security/          # Personne 2
    ├── jwt_verifier.py  # signature et expiration
    ├── middleware.py    # lecture du token, 401
    └── rbac.py          # rôles par route, 403
```

## Dépendances avec les autres personnes

- Personne 3 (Auth) fournit à Personne 2 : l'algorithme, la clé et le contenu du token (`sub`, `role`, `iat`, `exp`). Voir `docs/contrats-api/00-conventions.md`.
- La matrice RBAC se construit à partir de la colonne « Rôles » de chaque fichier de `docs/contrats-api/`.

## Configuration

Copier `.env.example` (à la racine du dépôt) en `.env`, puis renseigner les URLs des services, `JWT_SECRET`, `JWT_ALGORITHM` et `GATEWAY_TIMEOUT_SECONDS`. Ne jamais committer `.env`.

## Lancement local

```bash
cd backend/passerelle-api
python -m venv .venv
source .venv/bin/activate        # Windows : .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Swagger : http://localhost:8000/docs

## Tests

```bash
pytest
```

| Fichier | Vérifie |
|---|---|
| `test_proxy.py` | Une requête vers chacun des 7 services passe par la passerelle |
| `test_errors.py` | Toutes les erreurs suivent le format `{code, message}` |
| `test_jwt_rbac.py` | 401 sans token ou token expiré, 403 pour un rôle non autorisé, tous les rôles testés |

## Tester sans les autres services

Lancer de petits services fictifs (mocks) sur les ports 8001 à 8008, puis pointer les URLs du `.env` vers eux. Quand un vrai service est prêt, changer uniquement son URL dans `.env`.

## Git

- Branches : `feat/security-gateway` (ou `feature/gateway-routing`, `feature/gateway-jwt-rbac`).
- Commits : `[SSCI-64] message`.
- Pull Request relue par au moins une autre personne.
