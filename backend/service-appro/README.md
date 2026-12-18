# service-appro

Service Approvisionnements (Epic 3, Personne 1) : fournisseurs, contrats, commandes fournisseur, réception de marchandise (entrée en stock) et calcul de réapprovisionnement.

Les tables suivent le schéma SQL `approvisionnements` de l'équipe (`fournisseur`, `contrat`, `produit_fournisseur`, `commande_fournisseur`, `ligne_commande_fournisseur`). `id_produit`, `id_entrepot` et `id_responsable_achats` référencent d'autres services (pas de clé étrangère).

## Installation et lancement

```bash
python -m venv .venv
source .venv/bin/activate   # Windows : .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env        # sans .env : SQLite local (appro.db) et appel au service Stocks activé
uvicorn app.main:app --reload --port 8003
```

Swagger : http://localhost:8003/docs. Pour lancer le service seul, mettre `STOCKS_ACTIVE=false` dans `.env`.

## Endpoints

| Méthode | Route | Rôle |
|---|---|---|
| POST / GET | `/api/appro/fournisseurs` | Créer, lister (filtres : `statut`, `ville`, `region`, `q`) |
| GET / PATCH / DELETE | `/api/appro/fournisseurs/{id}` | Lire, modifier (partiel), supprimer (409 s'il a des contrats ou commandes : passer en INACTIF) |
| POST / GET | `/api/appro/contrats` | Créer, lister (filtres : `id_fournisseur`, `en_cours`) |
| GET / PATCH / DELETE | `/api/appro/contrats/{id}` | Lire, modifier, supprimer |
| POST / GET | `/api/appro/commandes-fournisseur` | Créer une commande (BROUILLON, numéro `CF-AAAAMMJJ-NNNNN`), lister (`id_fournisseur`, `statut`) |
| GET / DELETE | `/api/appro/commandes-fournisseur/{id}` | Lire, supprimer (BROUILLON seulement) |
| PATCH | `/api/appro/commandes-fournisseur/{id}/statut` | Changer le statut (transitions contrôlées) |
| POST | `/api/appro/commandes-fournisseur/{id}/reception` | Réception partielle ou totale + entrée en stock |
| POST | `/api/appro/commandes-fournisseur/retards/detecter` | Passe en EN_RETARD les commandes dont la livraison prévue est dépassée |
| POST | `/api/optimization/replenishment` | Stock de sécurité, seuil de réappro, quantité économique (QEC) |

### Statuts d'une commande fournisseur

`BROUILLON → ENVOYEE → CONFIRMEE → EXPEDIEE → LIVREE`, avec les sorties `REFUSEE` (depuis ENVOYEE), `ANNULEE` (avant expédition) et `EN_RETARD`. `LIVREE` est posé automatiquement quand toutes les lignes sont entièrement reçues.

### Réception et service Stocks

À chaque ligne reçue, le service appelle `POST {STOCKS_URL}{STOCKS_ENTREE_PATH}` (par défaut `/api/stock/in`, route actuelle du service Stocks) avec `{id_produit, id_entrepot, quantite}`. Chaque ligne est d'abord enregistrée côté Stocks puis ici : si Stocks échoue, la réception s'arrête (502) et les lignes déjà traitées restent cohérentes ; renvoyer la réception pour le reste. Si l'équipe Stocks expose la route du contrat (`/api/inventory/movements`), il suffit de changer `STOCKS_ENTREE_PATH`.

### Formules de réapprovisionnement

- Stock de sécurité : `SS = z × σ_jour × √L`, avec `z` le quantile du niveau de service (95 % par défaut).
- Seuil de réapprovisionnement : `ROP = d × L + SS`.
- Quantité économique : `QEC = √(2 × D × S / H)`, avec `D = d × 365`.
- Un produit est « à commander » quand `stock + déjà commandé ≤ ROP` ; la quantité proposée est la QEC.

`d` = demande moyenne par jour, `L` = délai fournisseur (jours), `S` = coût de commande, `H` = coût de stockage unitaire annuel.

## Tests

```bash
pytest
```
