# Projet_SSCI — Plateforme Supply Chain

Plateforme intelligente de gestion et d'optimisation de la chaîne logistique (**Smart Supply Chain Intelligence**).

## Organisation de l'équipe (Scrum)

* **Product Owner (PO) :** Ayoub El Khadir
* **Scrum Master (SM) :** Fatima Chourad

| Module (Epic Jira) | Pilote (Squad Lead) | Branche Git |
| :--- | :--- | :--- |
| Gestion des stocks et entrepôts | Oumaima Afkir | `feat/stocks` |
| Gestion des commandes clients | Fatima Zahrae Slimani | `feat/commandes` |
| Gestion des livraisons et transport | Nouhaila Achmid | `feat/livraisons` |
| Optimisation des tournées (VRP) | Yassine Azdad | `feat/vrp` |
| Finance / FinTech & Contrats d'API | Nassrallah Kabdani | `feat/finance` |
| Approvisionnements et fournisseurs | Salma Elakhssassi | `feat/fournisseurs` |
| Data Analytics, BI & Dataset initial | Mohamed Amine El Boutaybi | `feat/data-bi` |

## Structure du dépôt

* `docs/conception/` : Livrables du Sprint 1 (Diagrammes UML, MLD, Architecture, Specs)
* `backend/` : API & logique métier *(à venir — Sprint 2)*
* `frontend/` : Interface utilisateur *(à venir — Sprint 2)*


## Workflow Git & Jira

1. **Aucune modification directe sur `main` :** chaque pilote travaille sur sa propre branche (`docs/<module>` pour la conception, `feat/<module>` pour le code) puis ouvre une **Pull Request**.
2. **Convention des commits :** toujours inclure la clé du ticket Jira au début du message :
   * Exemple : `[SSCI-24] Ajout du diagramme de cas d'utilisation commandes`
