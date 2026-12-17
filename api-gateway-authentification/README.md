# SmartSupply AI — Gateway & Authentification

Partie du projet intégrateur **SmartSupply AI** (Supply Chain 4.0) : l'API Gateway (routage, JWT, RBAC) et le service d'authentification. Entreprise fictive : *Atlas Distribution Logistics*.

## Architecture

```
Client (React)
      |
      v
API Gateway  :8000   -> routage, vérification JWT, contrôle des rôles, erreurs JSON
      |
      +--> auth-service      :8001   (login, tokens signés)
      +--> commandes         :8002   (mock pour les tests)
      +--> stocks, appro, vrp, finance, ia   (services des autres équipes)

PostgreSQL :5432  (un schéma par service)
```

## Répartition des tâches

| Personne | Tâche | Dossier |
|---|---|---|
| Personne 1 | Routage & proxy API Gateway, erreurs HTTP en JSON | `api-gateway/app/routes`, `api-gateway/app/errors` |
| Personne 2 | Middleware JWT & contrôle des rôles (RBAC) | `api-gateway/app/security` |
| Personne 3 | Service Authentification (`POST /api/auth/login`, tokens, bonus `reinitialisation_mdp`) | `auth-service/` |

## Prérequis

- Git
- Docker et Docker Compose
- Python 3.11+ (pour développer sans Docker)

## Installation

```bash
git clone <url-du-depot>
cd smartsupply-platform
cp .env.example .env      # puis adapter les valeurs (ne jamais committer .env)
```

## Lancement

```bash
docker compose up --build
```

| Service | URL |
|---|---|
| API Gateway | http://localhost:8000 |
| Swagger Gateway | http://localhost:8000/docs |
| Auth service | http://localhost:8001/docs |
| Mock commandes | http://localhost:8002/docs |

## Documentation

- `docs/api-contracts.md` : routes, formats JSON, codes d'erreur
- `docs/jwt-contract.md` : contenu du token, algorithme, rôles
- `docs/rbac-matrix.md` : droits par rôle et par route

## Workflow Git

- `main` : version stable (protégée)
- `develop` : intégration
- `feature/<nom>` : développement d'une fonctionnalité

Chaque changement passe par une **Pull Request vers `develop`**, relue par au moins un autre étudiant. Ne jamais committer de mot de passe, clé ou fichier `.env`.

## Branches prévues

- `feature/gateway-routing` (Personne 1)
- `feature/gateway-jwt-rbac` (Personne 2)
- `feature/auth-login` (Personne 3)
- `feature/auth-reset-password` (Personne 3, bonus)
