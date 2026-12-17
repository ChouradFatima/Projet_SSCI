# SmartSupply AI : jeu de données

Données de démonstration d’Atlas Distribution Logistics, entreprise fictive de distribution au Maroc. Projet pédagogique Supply Chain 4.0.

## Contenu

| Dossier | Contenu |
|---|---|
| `dataset/csv/` | 14 CSV métier|
| `pdf_corpus/` | 40 PDF pour le RAG : 25 contrats, 10 procédures, 5 factures |

Volumes : 500 produits, 1 000 clients, 50 fournisseurs, 5 entrepôts, 30 véhicules, 20 000 commandes, 60 000 lignes, 15 000 livraisons, 5 000 factures.

## Limites connues

- Les mots de passe sont des hash factices : les régénérer avant de tester la connexion.
- Aucune table transporteur pour `DIM_CARRIER`.
- Dates de livraison, stocks et factures comportent des incohérences à corriger.
- Données arrêtées au 10/12/2026.

Détails et dictionnaire de données : `CONTEXT_SmartSupply_AI.md`.

## Source et licence

Données dérivées de [Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) (Olist, Kaggle), sous licence [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). Usage non commercial.

Modifications : échantillonnage, localisation au Maroc, identités synthétiques, conversion en MAD, décalage des dates.

Données cartographiques : © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), ODbL.

Les opérations financières sont simulées : aucun paiement ni donnée bancaire réelle.
