# SmartSupply AI : contexte du jeu de données

## 1. Source et licence
- Source : Brazilian E-Commerce Public Dataset by Olist, https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce. Données réelles anonymisées (2016-2018), transformées en contexte marocain.
- Licence **[V]** : CC BY-NC-SA 4.0 : attribution, usage non commercial, partage des adaptations sous la même licence. Les CSV dérivés d’Olist sont donc à publier sous CC BY-NC-SA 4.0.
- Attribution proposée pour GitHub : « Données dérivées de “Brazilian E-Commerce Public Dataset by Olist” (Olist, Kaggle), CC BY-NC-SA 4.0, https://creativecommons.org/licenses/by-nc-sa/4.0/. Modifications : échantillonnage, localisation au Maroc, identités synthétiques, conversion en MAD, décalage des dates. »

| Fichier Olist | Octets décompressés | Retenu |
|---|---|---|
| olist_customers_dataset.csv | 9 033 957 | oui |
| olist_orders_dataset.csv | 17 654 914 | oui |
| olist_order_items_dataset.csv | 15 438 671 | oui |
| olist_order_payments_dataset.csv | 5 777 138 | oui |
| olist_products_dataset.csv | 2 379 446 | oui |
| olist_sellers_dataset.csv | 174 703 | oui |
| product_category_name_translation.csv | 2 613 | oui |
| olist_geolocation_dataset.csv | non mesuré | non |
| olist_order_reviews_dataset.csv | non mesuré | non |

Kaggle indique 126 186 995 octets au total ; les deux exclus pèseraient ensemble environ 75,7 Mo **[I]**. Tailles compressées non vérifiées. Motifs d’exclusion **[I]** : la géolocalisation est brésilienne (remplacée par une génération marocaine) ; les avis ne sont demandés par aucun module du cahier des charges.

## 2. Entreprise et exigences
Atlas Distribution Logistics (fictive) distribue des produits alimentaires et de consommation dans plusieurs régions du Maroc. **[V]**

Volumes : 500 produits, 1 000 clients, 50 fournisseurs, 5 entrepôts, 30 véhicules, 20 000 commandes, 60 000 lignes, 15 000 livraisons, 5 000 factures, 30 à 50 PDF (40 fournis). **[V]**

Scénarios et données de test :
1. Prévenir une rupture : entrepôt 1, produits sous le point de commande : 3, 4, 8, 12, 13, 15.
2. Optimiser une tournée : commandes, véhicules, capacités, fenêtres 08:00-12:00, 10:00-14:00, 14:00-18:00.
3. Décalage de trésorerie : échéances fournisseurs contre encaissements clients (facture.csv).
4. Interroger un contrat : conditions de paiement, avec sources (25 contrats).
5. Multi-agents : rupture et retard combinés, avec validation humaine.

### Gouvernance
- Données synthétiques ou légalement réutilisables, aucune donnée personnelle réelle. FinTech simulé : aucun paiement réel ni donnée bancaire.
- Secrets en variables d’environnement ou GitHub Secrets ; jamais de mot de passe, clé ou .env dans le dépôt.
- Branches main, develop, feature/nom ; Pull Request relue par un autre étudiant ; CI sur chaque PR.
- README par composant : prérequis, installation, configuration, lancement.
- L2 : architecture, UML, modèle relationnel, modèle dimensionnel, dictionnaire de données.
- L9 : README, guide d’installation, guide utilisateur, documentation API, limites connues.
- Actions sensibles des agents soumises à approbation humaine ; API authentifiées ; accès par rôle.

## 3. Modèle dimensionnel Snowflake (cible, non construit)
| Table | Source CSV |
|---|---|
| DIM_DATE | dim_date |
| DIM_PRODUIT | produit |
| DIM_CLIENT | client |
| DIM_ENTREPOT| entrepot |
| DIM_FOURNISSEUR | fournisseur |
| DIM_TRANSPORTEUR | aucune source (vehicule comme substitut possible) |
| FACT_COMMANDE | commande_client + ligne_commande |
| FACT_LIVRAISON | livraison |
| FACT_STOCK | stock_entrepot + mouvement_stock |
| FACT_TRANSPORT | livraison + vehicule (tournee après VRP) |
| FACT_FACTURES | facture |

## 4. Règles de modélisation (d’après schema_postgresql.sql ; SSCI-17 à recontrôler)
- Noms en minuscules, singulier, underscore ; PK id_<entité>. Types : INTEGER, DECIMAL, DATE, TIMESTAMP, VARCHAR, BOOLEAN ; statuts en majuscules. Les montants sont en DECIMAL(12,2).
- Schémas métiers : stock, commandes, livraisons, vrp, finance, approvisionnement ; plus auth. FK internes uniquement ; références inter-services sans FK.
- Propriété par squad **[I]** : Stocks → stock ; Commandes → commandes ; Approvisionnements → approvisionnement ; Livraisons → livraisons (vrp et finance à attribuer).
- À valider en commun : schéma auth et table utilisateur ; nom id_commande dans commande_client.

## 5. Pipeline de génération [D]
| Script | Rôle attendu [I] |
|---|---|
| config.py | paramètres |
| 01_extract_clean_sample.py | nettoyage, échantillon, IDs entiers |
| 02_geo_morocco.py | localisation marocaine |
| 02b_exact_route_osrm.py | points et distances sur le réseau routier |
| 03_transform_enrich.py | tables métier |
| 04_generate_rag_pdfs.py | 40 PDF |
| 05_validate_export_sql.py | contrôles et export SQL |

- Dossiers : data/raw → data/work → data/final, data/mappings, pdf_corpus. **[V]**
- Paramètres : SEED (valeur inconnue) ; TAUX_BRL_MAD = 2.0 (déduit des prix) ; TARGET_END_DATE = 2026-12-10 ; MIN_DISTANCE_M = 200.
- Fenêtre temporelle : dates Olist décalées en période continue ; commandes du 29/08/2026 au 10/12/2026. **[V]**
- Mapping : hash Olist → entier via data/mappings (client, commande, produit, fournisseur). **[V]** map_client a 19 758 lignes pour 1 000 clients exportés.
- Sortie : 14 CSV métier + dim_date.csv + 40 PDF. **[V]**
- Géographie **[D]** : zones terrestres, réseau routier OpenStreetMap via osmnx, projection UTM pour les distances, calage des entrepôts, contrôle visuel Folium/satellite. OSRM attend lon,lat ; Folium et les CSV utilisent lat puis lon.

## 6. Dictionnaire de données

### stock.entrepot : Entrepôts

| Colonne | Type | Clé / contrainte | Valeurs observées |
|---|---|---|---|
| id_entrepot | INTEGER | PK |  |
| code_entrepot | VARCHAR(20) | unique |  |
| nom_entrepot | VARCHAR(120) |  |  |
| type_entrepot | VARCHAR(20) |  | PRINCIPAL, REGIONAL |
| nom_responsable | VARCHAR(120) |  |  |
| email | VARCHAR(150) |  |  |
| telephone | VARCHAR(25) |  |  |
| ville | VARCHAR(60) |  |  |
| region | VARCHAR(80) |  |  |
| adresse | VARCHAR(250) |  |  |
| code_postal | VARCHAR(10) |  |  |
| latitude | DECIMAL(9,6) |  |  |
| longitude | DECIMAL(9,6) |  |  |
| capacite_max | INTEGER |  |  |
| surface_m2 | INTEGER |  |  |
| cout_stockage_mensuel | DECIMAL(12,2) |  |  |
| horaire_ouverture | VARCHAR(30) |  |  |
| actif | BOOLEAN |  |  |

### stock.produit : Catalogue et paramètres de stock

| Colonne | Type | Clé / contrainte | Valeurs observées |
|---|---|---|---|
| id_produit | INTEGER | PK |  |
| sku | VARCHAR(30) | unique |  |
| reference | VARCHAR(30) | unique |  |
| designation | VARCHAR(150) |  |  |
| marque | VARCHAR(80) |  |  |
| description | VARCHAR(250) |  |  |
| categorie | VARCHAR(80) |  |  |
| unite_mesure | VARCHAR(20) |  | CARTON_12, PACK_6, PALETTE, UNITE |
| prix_unitaire | DECIMAL(12,2) |  |  |
| cout_achat | DECIMAL(12,2) |  |  |
| tva_taux | DECIMAL(5,2) |  |  |
| poids_kg | DECIMAL(8,3) |  |  |
| volume_m3 | DECIMAL(8,4) |  |  |
| seuil_stock | INTEGER |  |  |
| stock_securite | INTEGER |  |  |
| point_commande | INTEGER |  |  |
| eoq_estime | INTEGER |  |  |
| cout_stockage | DECIMAL(12,2) |  |  |
| cout_commande | DECIMAL(12,2) |  |  |
| cout_rupture | DECIMAL(12,2) |  |  |
| perissable | BOOLEAN |  |  |
| duree_conservation_jours | INTEGER |  |  |
| id_fournisseur | INTEGER | réf. logique → approvisionnement.fournisseur |  |
| date_creation | DATE |  |  |
| actif | BOOLEAN |  |  |

### stock.stock_entrepot : Stock par entrepôt et produit

| Colonne | Type | Clé / contrainte | Valeurs observées |
|---|---|---|---|
| id_stock_entrepot | INTEGER | PK |  |
| id_entrepot | INTEGER | FK → stock.entrepot |  |
| id_produit | INTEGER | FK → stock.produit |  |
| quantite_disponible | INTEGER |  |  |
| stock_reserve | INTEGER |  |  |
| quantite_en_commande | INTEGER |  |  |
| stock_securite | INTEGER |  |  |
| point_commande | INTEGER |  |  |
| date_mise_a_jour | TIMESTAMP |  |  |

### stock.mouvement_stock : Entrées, sorties, transferts, ajustements

| Colonne | Type | Clé / contrainte | Valeurs observées |
|---|---|---|---|
| id_mouvement_stock | INTEGER | PK |  |
| id_entrepot | INTEGER | FK → stock.entrepot |  |
| id_produit | INTEGER | FK → stock.produit |  |
| type_mouvement | VARCHAR(20) |  | AJUSTEMENT, ENTREE, SORTIE, TRANSFERT |
| quantite | INTEGER |  |  |
| motif | VARCHAR(120) |  |  |
| date_mouvement | TIMESTAMP |  |  |

### commandes.client : Clients fictifs géolocalisés

| Colonne | Type | Clé / contrainte | Valeurs observées |
|---|---|---|---|
| id_client | INTEGER | PK |  |
| code_client | VARCHAR(20) | unique |  |
| nom | VARCHAR(120) |  |  |
| nom_contact | VARCHAR(120) |  |  |
| email | VARCHAR(150) |  |  |
| telephone | VARCHAR(25) |  |  |
| ice_fictif | VARCHAR(20) |  |  |
| region | VARCHAR(80) |  |  |
| ville | VARCHAR(60) |  |  |
| adresse | VARCHAR(250) |  |  |
| code_postal | VARCHAR(10) |  |  |
| latitude | DECIMAL(9,6) |  |  |
| longitude | DECIMAL(9,6) |  |  |
| segment | VARCHAR(20) |  | EPICERIE, GMS, GROSSISTE, HORECA, SUPERETTE |
| delai_paiement_jours | INTEGER |  |  |
| plafond_credit | DECIMAL(12,2) |  |  |
| note_fiabilite | DECIMAL(4,2) |  |  |
| id_entrepot_proche | INTEGER | réf. logique → stock.entrepot |  |
| date_inscription | DATE |  |  |
| actif | BOOLEAN |  |  |

### commandes.commande_client : En-têtes des commandes

| Colonne | Type | Clé / contrainte | Valeurs observées |
|---|---|---|---|
| id_commande | INTEGER | PK |  |
| reference_commande | VARCHAR(30) | unique |  |
| id_client | INTEGER | FK → commandes.client |  |
| date_commande | TIMESTAMP |  |  |
| date_livraison_souhaitee | DATE |  |  |
| canal | VARCHAR(20) |  | COMMERCIAL, EDI, TELEPHONE, WEB |
| mode_paiement | VARCHAR(20) |  | CHEQUE, EFFET, ESPECES_SIMULE, VIREMENT |
| priorite | VARCHAR(20) |  | BASSE, NORMALE, URGENTE |
| montant_ht | DECIMAL(12,2) |  |  |
| montant_tva | DECIMAL(12,2) |  |  |
| montant_total | DECIMAL(12,2) |  |  |
| statut | VARCHAR(20) |  | ANNULEE, EN_COURS, EN_PREPARATION, LIVREE |

### commandes.ligne_commande : Détail des commandes

| Colonne | Type | Clé / contrainte | Valeurs observées |
|---|---|---|---|
| id_ligne_commande | INTEGER | PK |  |
| id_commande | INTEGER | FK → commandes.commande_client |  |
| id_produit | INTEGER | réf. logique → stock.produit |  |
| quantite | INTEGER |  |  |
| prix_unitaire | DECIMAL(12,2) |  |  |
| remise_pct | DECIMAL(5,2) |  |  |
| tva_taux | DECIMAL(5,2) |  |  |
| montant_ligne_ht | DECIMAL(12,2) |  |  |
| montant_ligne_tva | DECIMAL(12,2) |  |  |

### approvisionnement.fournisseur : Fournisseurs fictifs

| Colonne | Type | Clé / contrainte | Valeurs observées |
|---|---|---|---|
| id_fournisseur | INTEGER | PK |  |
| code_fournisseur | VARCHAR(20) | unique |  |
| raison_sociale | VARCHAR(150) |  |  |
| categorie_principale | VARCHAR(80) |  |  |
| nom_contact | VARCHAR(120) |  |  |
| email | VARCHAR(150) |  |  |
| telephone | VARCHAR(25) |  |  |
| ice_fictif | VARCHAR(20) |  |  |
| adresse | VARCHAR(250) |  |  |
| ville | VARCHAR(60) |  |  |
| region | VARCHAR(80) |  |  |
| code_postal | VARCHAR(10) |  |  |
| latitude | DECIMAL(9,6) |  |  |
| longitude | DECIMAL(9,6) |  |  |
| delai_livraison_jours | INTEGER |  |  |
| conditions_paiement | VARCHAR(80) |  |  |
| delai_paiement_jours | INTEGER |  |  |
| devise | VARCHAR(10) |  |  |
| score_fiabilite | DECIMAL(4,2) |  |  |
| taux_retour | DECIMAL(4,2) |  |  |
| note_qualite | DECIMAL(4,2) |  |  |
| date_creation | DATE |  |  |
| actif | BOOLEAN |  |  |

### approvisionnement.commande_fournisseur : Commandes d’achat

| Colonne | Type | Clé / contrainte | Valeurs observées |
|---|---|---|---|
| id_commande_fournisseur | INTEGER | PK |  |
| reference_commande | VARCHAR(30) | unique |  |
| id_fournisseur | INTEGER | FK → approvisionnement.fournisseur |  |
| id_entrepot | INTEGER | réf. logique → stock.entrepot |  |
| date_commande | DATE |  |  |
| date_prevue_reception | DATE |  |  |
| date_reception_reelle | DATE | nullable |  |
| montant_ht | DECIMAL(12,2) |  |  |
| montant_tva | DECIMAL(12,2) |  |  |
| montant_total | DECIMAL(12,2) |  |  |
| statut | VARCHAR(20) |  | ANNULEE, BROUILLON, ENVOYEE, EN_RETARD, RECEPTIONNEE |

### approvisionnement.ligne_commande_fournisseur : Détail des achats

| Colonne | Type | Clé / contrainte | Valeurs observées |
|---|---|---|---|
| id_ligne_commande_fournisseur | INTEGER | PK |  |
| id_commande_fournisseur | INTEGER | FK → approvisionnement.commande_fournisseur |  |
| id_produit | INTEGER | réf. logique → stock.produit |  |
| quantite_commandee | INTEGER |  |  |
| quantite_recue | INTEGER |  |  |
| prix_achat_unitaire | DECIMAL(12,2) |  |  |
| tva_taux | DECIMAL(5,2) |  |  |
| montant_ligne_ht | DECIMAL(12,2) |  |  |
| montant_ligne_tva | DECIMAL(12,2) |  |  |

### livraisons.vehicule : Flotte

| Colonne | Type | Clé / contrainte | Valeurs observées |
|---|---|---|---|
| id_vehicule | INTEGER | PK |  |
| immatriculation | VARCHAR(30) | unique |  |
| type_vehicule | VARCHAR(20) |  | CAMION_3T5, CAMION_7T5, FOURGON, FRIGORIFIQUE, SEMI_REMORQUE |
| marque_modele | VARCHAR(80) |  |  |
| id_entrepot | INTEGER | réf. logique → stock.entrepot |  |
| capacite_kg | INTEGER |  |  |
| capacite_m3 | DECIMAL(8,2) |  |  |
| est_frigorifique | BOOLEAN |  |  |
| carburant | VARCHAR(20) |  |  |
| consommation_100km | DECIMAL(6,2) |  |  |
| vitesse_moyenne_kmh | DECIMAL(6,2) |  |  |
| cout_km | DECIMAL(12,2) |  |  |
| nom_chauffeur | VARCHAR(120) |  |  |
| telephone_chauffeur | VARCHAR(25) |  |  |
| statut | VARCHAR(20) |  | DISPONIBLE, EN_TOURNEE, MAINTENANCE |
| disponible | BOOLEAN |  |  |

### livraisons.livraison : Livraisons et fenêtres horaires

| Colonne | Type | Clé / contrainte | Valeurs observées |
|---|---|---|---|
| id_livraison | INTEGER | PK |  |
| reference_livraison | VARCHAR(30) | unique |  |
| id_commande | INTEGER | réf. logique → commandes.commande_client |  |
| id_vehicule | INTEGER | FK → livraisons.vehicule |  |
| date_prevue | DATE |  |  |
| date_reelle | DATE | nullable |  |
| fenetre_debut | VARCHAR(5) |  |  |
| fenetre_fin | VARCHAR(5) |  |  |
| distance_estimee_km | DECIMAL(8,2) |  |  |
| poids_total_kg | DECIMAL(10,2) |  |  |
| volume_total_m3 | DECIMAL(8,4) |  |  |
| cout_livraison | DECIMAL(12,2) |  |  |
| motif_retard | VARCHAR(100) | nullable | Conditions meteo, Indisponibilite client, Panne mineure vehicule, Retard preparation depot, Trafic dense |
| statut | VARCHAR(20) |  | EN_COURS, EN_RETARD, LIVREE |

### vrp.tournee : Résultat VRP (aucun CSV)

| Colonne | Type | Clé / contrainte | Valeurs observées |
|---|---|---|---|
| id_tournee | INTEGER | PK |  |
| id_vehicule | INTEGER | réf. logique → livraisons.vehicule |  |
| date_tournee | DATE |  |  |
| distance_totale_km | DECIMAL(10,2) | nullable |  |
| cout_total | DECIMAL(12,2) | nullable |  |
| statut | VARCHAR(20) |  |  |

### vrp.arret_tournee : Arrêts ordonnés (aucun CSV)

| Colonne | Type | Clé / contrainte | Valeurs observées |
|---|---|---|---|
| id_arret_tournee | INTEGER | PK |  |
| id_tournee | INTEGER | FK → vrp.tournee |  |
| id_livraison | INTEGER | réf. logique → livraisons.livraison |  |
| ordre_visite | INTEGER |  |  |

### finance.facture : Factures clients et fournisseurs

| Colonne | Type | Clé / contrainte | Valeurs observées |
|---|---|---|---|
| id_facture | INTEGER | PK |  |
| reference_facture | VARCHAR(30) | unique |  |
| id_commande | INTEGER | réf. logique → commandes.commande_client; nullable |  |
| id_client | INTEGER | réf. logique → commandes.client; nullable |  |
| id_commande_fournisseur | INTEGER | réf. logique → approvisionnement.commande_fournisseur; nullable |  |
| id_fournisseur | INTEGER | réf. logique → approvisionnement.fournisseur; nullable |  |
| type_facture | VARCHAR(20) |  | CLIENT, FOURNISSEUR |
| montant_ht | DECIMAL(12,2) |  |  |
| montant_tva | DECIMAL(12,2) |  |  |
| montant_total | DECIMAL(12,2) |  |  |
| date_emission | DATE |  |  |
| date_echeance | DATE |  |  |
| date_paiement | DATE | nullable |  |
| mode_paiement_simule | VARCHAR(20) |  |  |
| conditions_paiement | VARCHAR(80) |  |  |
| devise | VARCHAR(10) |  |  |
| statut | VARCHAR(20) |  | EN_ATTENTE, EN_RETARD, PAYEE |

### auth.utilisateur : Comptes et rôles

| Colonne | Type | Clé / contrainte | Valeurs observées |
|---|---|---|---|
| id_utilisateur | INTEGER | PK |  |
| nom_complet | VARCHAR(120) |  |  |
| email | VARCHAR(150) | unique |  |
| telephone | VARCHAR(25) |  |  |
| role | VARCHAR(20) |  | ADMIN, APPROVISIONNEMENT, CLIENT, COMMERCIAL, DIRECTION, FINANCE, LOGISTIQUE |
| id_entrepot | INTEGER | réf. logique → stock.entrepot; nullable |  |
| mot_de_passe_hash | VARCHAR(120) |  |  |
| date_creation | DATE |  |  |
| actif | BOOLEAN |  |  |
