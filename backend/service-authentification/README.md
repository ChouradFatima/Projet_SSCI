# service-authentification

Gère les comptes utilisateurs, les rôles, la connexion et l'émission des tokens JWT signés.

## Responsable

Personne 3 (squad Sécurité & API Gateway, SSCI-64).

## Routes (via la passerelle)

| Méthode | Route | Rôle | Description |
|---|---|---|---|
| POST | `/api/auth/login` | public | Connexion, renvoie un token |
| POST | `/api/auth/logout` | tous | Déconnexion |
| GET | `/api/auth/me` | tous | Profil de l'utilisateur connecté |
| POST | `/api/auth/password-reset/request` | public | Demande de réinitialisation (bonus) |
| POST | `/api/auth/password-reset/confirm` | public | Nouveau mot de passe (bonus) |
| GET | `/api/roles` | administrateur | Liste des rôles |
| GET | `/api/users` | administrateur | Liste des comptes |
| POST | `/api/users` | administrateur | Créer un compte |
| GET | `/api/users/{id}` | administrateur | Détail |
| PUT | `/api/users/{id}` | administrateur | Modifier, attribuer un rôle |
| DELETE | `/api/users/{id}` | administrateur | Désactiver |

Détails (JSON, erreurs) : `docs/contrats-api/02-service-authentification.md`.

## Rôles

`administrateur`, `commercial`, `responsable_logistique`, `responsable_achat` (confirmés), `responsable_stock` et `responsable_finance` (à confirmer). Voir `docs/contrats-api/00-conventions.md`.

## Token JWT

```json
{ "sub": "3", "role": "commercial", "iat": 1766000000, "exp": 1766003600 }
```

Durée de vie : 60 minutes. Algorithme et clé : à valider avec Personne 2, puis renseignés dans `.env` (`JWT_ALGORITHM`, `JWT_SECRET`).

## Sécurité

- Mots de passe hachés avec un algorithme lent (argon2 ou bcrypt), jamais stockés en clair.
- Même message d'erreur si l'email ou le mot de passe est faux.
- Clés et mots de passe uniquement dans `.env`, jamais dans Git.

## Bonus : table `reinitialisation_mdp`

| Colonne | Description |
|---|---|
| `id` | Identifiant |
| `id_utilisateur` | Utilisateur concerné |
| `token_hash` | Hash du token (le token en clair n'est jamais stocké) |
| `date_expiration` | Date limite de validité |
| `utilise` | Le token ne sert qu'une seule fois |

## Structure

```
app/
├── main.py             # application FastAPI
├── config.py           # lecture du .env
├── database.py         # connexion PostgreSQL (SQLAlchemy), schéma "auth"
├── seed.py             # comptes de test, un par rôle
├── models/              # tables : utilisateur, role, reinitialisation_mdp
├── schemas/             # formats JSON (Pydantic)
├── routers/
│   ├── auth.py          # login, logout, me, password-reset
│   └── users.py         # users et roles
└── services/
    ├── password.py      # hachage et vérification
    ├── token.py         # création du JWT
    └── reset.py         # token de réinitialisation (bonus)
```

## Données de test

`app/seed.py` crée un compte par rôle. Données fictives uniquement, aucune donnée réelle.

## Lancement local

```bash
cd backend/service-authentification
python -m venv .venv
source .venv/bin/activate        # Windows : .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8001
```

Swagger : http://localhost:8001/docs

## Tests

```bash
pytest
```

| Fichier | Vérifie |
|---|---|
| `test_login.py` | Login réussi, mauvais identifiants (401), compte désactivé (403) |
| `test_token.py` | Contenu, signature et expiration du token |

## Git

- Branches : `feature/auth-login`, `feature/auth-reset-password` (bonus).
- Commits : `[SSCI-64] message`.
- Pull Request relue par au moins une autre personne.
