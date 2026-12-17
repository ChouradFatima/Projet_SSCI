# Matrice RBAC

Proposition de départ : ✅ = autorisé, ❌ = refusé. À valider avec l'équipe Web & API.

| Route | admin | direction | logistique | stock | achats | finance |
|---|---|---|---|---|---|---|
| POST /api/auth/login (public) | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| GET /api/products | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ |
| GET /api/inventory | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ |
| GET /api/orders | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| POST /api/orders | ✅ | ❌ | ✅ | ❌ | ✅ | ❌ |
| POST /api/optimization/routes | ✅ | ❌ | ✅ | ❌ | ❌ | ❌ |
| POST /api/optimization/replenishment | ✅ | ❌ | ❌ | ✅ | ✅ | ❌ |
| POST /api/forecast/demand | ✅ | ✅ | ❌ | ✅ | ✅ | ❌ |
| POST /api/rag/ask | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| POST /api/agents/run | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ |
| GET /api/finance/cashflow | ✅ | ✅ | ❌ | ❌ | ❌ | ✅ |
| POST /api/finance/simulate | ✅ | ❌ | ❌ | ❌ | ❌ | ✅ |

## Règles

- Route absente de la matrice : refusée par défaut (`403`).
- Routes publiques : uniquement `/api/auth/login` (et `/docs` en développement).
- Toute modification de cette matrice passe par une Pull Request.
