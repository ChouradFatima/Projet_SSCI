# Services simulés (mocks)

Petits services FastAPI renvoyant des données fictives. Ils permettent à la Personne 1 et à la Personne 2 de tester le routage, le JWT et le RBAC sans attendre les autres équipes.

## Contenu

- `commandes/` : simule `GET /api/orders` et `POST /api/orders`

## Utilisation

Lancé automatiquement par `docker compose up`, sur le port 8002.

Ces mocks ne doivent **pas** être utilisés en production ni en démonstration finale : remplacer par les vrais services dès qu'ils sont disponibles.
