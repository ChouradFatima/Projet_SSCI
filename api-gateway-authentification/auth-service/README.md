# Service Authentification

Gère les utilisateurs, la connexion et l'émission des tokens JWT signés.

## Responsable

**Personne 3**

## Endpoints

| Méthode | Route | Description |
|---|---|---|
| POST | `/api/auth/login` | Connexion : renvoie un JWT signé |
| POST | `/api/auth/password-reset/request` | Bonus : demande de réinitialisation |
| POST | `/api/auth/password-reset/confirm` | Bonus : nouveau mot de passe avec le token |

## Sécurité

- Mots de passe hachés avec un algorithme lent (argon2 ou bcrypt), jamais en clair.
- Message d'erreur identique si l'email ou le mot de passe est faux.
- JWT conforme à `docs/jwt-contract.md`.
- Clés et secrets uniquement dans les variables d'environnement.

## Bonus : table `reinitialisation_mdp`

Colonnes prévues : `id`, `id_utilisateur`, `token_hash`, `date_expiration`, `utilise`.

- Le token envoyé à l'utilisateur est aléatoire et long.
- Seul son **hash** est stocké en base.
- Le token expire et ne peut servir qu'une fois.

## Données de test

`app/seed.py` crée des utilisateurs de démonstration (un par rôle). Données fictives uniquement.

## Lancement local

```bash
cd auth-service
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8001
```

## Tests

```bash
pytest
```
