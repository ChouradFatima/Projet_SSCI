# Projet_SSCI — Plateforme Supply Chain

Plateforme intelligente de gestion et d'optimisation de la chaîne logistique (**Smart Supply Chain Intelligence**).

## Organisation de l'équipe (Scrum)

* **Product Owner (PO) :** Ayoub El Khadir
* **Scrum Master (SM) :** Fatima Chourad

| Module (Epic Jira) | Pilote (Squad Lead) | Branche Git |
| :--- | :--- | :--- |
| Gestion des stocks et entrepôts | Oumaima Afkir | `feat/stocks` |
| Gestion des commandes clients | Fatima Zahrae Slimani | `feat/commandes` |
| Gestion des livraisons et transport & Optimisation des tournées (VRP) | Nouhaila Achmid & Yassine Azdad | `feat/livraisons & vrp` |
| Finance / FinTech & Contrats d'API | Nassrallah Kabdani | `feat/finance` |
| Responsable Achat | Salma Elakhssassi | `feat/responsable-achat` |
| Data Analytics, BI & Dataset initial | Mohamed Amine El Boutaybi | `feat/data-bi` |

## Structure du dépôt

* `docs/conception/` : Livrables du Sprint 1 (Diagrammes UML, MLD, Architecture, Specs)

  (Déposez ici les diagrammes UML (cas d'utilisation, classes, séquence), MLD et spécifications par services :
    * `authentification/`
    * `stocks/`
    * `commandes/`
    * `livraisons & vrp/`
    * `finance/`
    * `responsable-achat/`
    * `data-bi/`

* `backend/` : API & logique métier *(à venir — Sprint 2)*
* `frontend/` : Interface utilisateur *(à venir — Sprint 2)*
    )

## Workflow Git & Jira

1. **Aucune modification directe sur `main` :** chaque pilote travaille sur sa propre branche (`docs/<module>` pour la conception, `feat/<module>` pour le code) puis ouvre une **Pull Request**.
2. **Convention des commits :** toujours inclure la clé du ticket Jira au début du message :
   * Exemple : `[SSCI-24] Ajout du diagramme de cas d'utilisation commandes`
  

## Organisation de l'équipe — Sprint 2 (Core Métier & API Gateway)


| Clé Jira | Epic / Module (Sprint 2) | Pilote (Squad Lead) | Branche Git |
| :--- | :--- | :--- | :--- |
| `SSCI-64` | Sécurité & API Gateway | Salma Elakhssassi | `feat/security-gateway` |
| `SSCI-65` | Commandes & Stocks | Oumaima Afkir | `feat/orders-stocks` |
| `SSCI-66` | Approvisionnements & VRP | Yassine Azdad | `feat/procurement-vrp` |
| `SSCI-67` | Finance, Facturation & Trésorerie | Nassrallah Kabdani | `feat/finance` |
| `SSCI-68` | Data & IA | Mohamed Amine El Boutaybi | `feat/data-ia` |
| `SSCI-69` | Frontend & DevOps | Fatima Zahrae Slimani | `feat/frontend-devops` |

## Stack technique

* **Backend :** Python / FastAPI (architecture microservices + Swagger/OpenAPI)
* **Base de données :** PostgreSQL + SQLAlchemy (un schéma par service)
* **Frontend :** React.js + TypeScript
* **Data & BI :** ELT Python, dbt, Snowflake, Power BI / Metabase
* **Optimisation & IA :** Google OR-Tools (VRP), Scikit-learn (prévision), LangChain / LangGraph (Sprint 3)
* **DevOps & CI/CD :** Docker Compose, GitHub Actions, Pytest

## Structure globale du dépôt

> **Note :** Chaque pilote est responsable de créer et maintenir l'arborescence interne (`app/`, `tests/`, `Dockerfile`, `requirements.txt`, etc.) de son propre microservice sur sa branche Git.

```text
Projet_SSCI/
├── docs/
│   ├── conception/                  # Livrables Sprint 1 (UML, MLD, Architecture, Specs)
│   └── contrats-api/                # Contrats Swagger / OpenAPI partagés
├── backend/
│   ├── passerelle-api/              # Épic 1 — Routage & Middleware JWT/RBAC
│   ├── service-authentification/    # Épic 1 — Authentification, rôles & jetons
│   ├── service-commandes/           # Épic 2 — Clients, commandes & historique des statuts
│   ├── service-stocks/              # Épic 2 — Produits, entrepôts, stocks & mouvements
│   ├── service-achat/               # Épic 3 — Responsable Achat : fournisseurs, contrats & achats
│   ├── service-livraisons/          # Épic 3 — Véhicules, livraisons & scan QR
│   ├── service-vrp/                 # Épic 3 — Optimisation des tournées (OR-Tools)
│   ├── service-finance/             # Épic 4 — Factures, paiements simulés & trésorerie
│   └── service-ia/                  # Épic 5 — Prévision ML, RAG & Agents IA
├── plateforme-donnees/              # Épic 5 — ELT Python, dbt, notebooks EDA & corpus RAG
├── frontend/                        # Épic 6 — Interface React.js + TypeScript
├── .github/workflows/               # Épic 6 — Pipeline CI (GitHub Actions + Pytest)
├── docker-compose.yml               # Lancement global de la plateforme
├── .env.example                     # Variables d'environnement (sans secrets)
└── README.md


   
