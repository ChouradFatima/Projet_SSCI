# Contrat JWT

Contrat entre la Personne 3 (qui signe le token) et la Personne 2 (qui le vérifie). Les valeurs marquées *à valider* doivent être confirmées en réunion.

## Contenu du token (claims)

| Claim | Description | Exemple |
|---|---|---|
| `sub` | Identifiant de l'utilisateur (`id_utilisateur`) | `"42"` |
| `role` | Rôle de l'utilisateur | `"admin"` |
| `iat` | Date d'émission | `1766000000` |
| `exp` | Date d'expiration | `1766003600` |

## Paramètres

| Élément | Valeur | Statut |
|---|---|---|
| Algorithme | HS256 (secret partagé) ou RS256 (clé privée Auth / clé publique Gateway) | à valider |
| Durée de vie | 60 minutes | à valider |
| Transport | En-tête `Authorization: Bearer <token>` | fixé |
| Stockage de la clé | Variable d'environnement, jamais dans Git | fixé |

## Rôles proposés

| Rôle | Description |
|---|---|
| `admin` | Administration complète |
| `direction` | Consultation globale, tableaux de bord |
| `logistique` | Livraisons, tournées, expéditions |
| `stock` | Produits, inventaire, réapprovisionnement |
| `achats` | Fournisseurs et commandes fournisseurs |
| `finance` | Factures, trésorerie, simulations |

Liste à valider avec l'équipe Web & API.

## Réponses de la Gateway

| Situation | Code |
|---|---|
| Token absent, mal formé, signature fausse ou expiré | 401 |
| Token valide mais rôle non autorisé pour la route | 403 |
