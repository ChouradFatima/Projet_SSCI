"""Calcul du stock de sécurité, du seuil de réapprovisionnement et de la quantité économique (QEC).

Formules (demande normale, délai fixe) :
    stock de sécurité   SS  = z x sigma_jour x sqrt(L)
    seuil de réappro    ROP = d x L + SS
    quantité économique EOQ = sqrt(2 x D x S / H)      avec D = d x jours_par_an
où d = demande moyenne/jour, L = délai (jours), z = quantile du niveau de service,
S = coût de commande, H = coût de stockage unitaire annuel.
"""

import math
from statistics import NormalDist

from app.schemas import ProduitReappro, ReapproResultat


def stock_securite(p: ProduitReappro) -> float:
    z = NormalDist().inv_cdf(p.niveau_service)
    return z * p.ecart_type_demande_jour * math.sqrt(p.delai_reappro_jours)


def seuil_reappro(p: ProduitReappro) -> float:
    return p.demande_moyenne_jour * p.delai_reappro_jours + stock_securite(p)


def quantite_economique(p: ProduitReappro, jours_par_an: int = 365) -> float:
    demande_annuelle = p.demande_moyenne_jour * jours_par_an
    return math.sqrt(2 * demande_annuelle * p.cout_commande / p.cout_stockage_unitaire_annuel)


def calculer(p: ProduitReappro, jours_par_an: int = 365) -> ReapproResultat:
    ss = stock_securite(p)
    rop = seuil_reappro(p)
    eoq = quantite_economique(p, jours_par_an)
    position = p.stock_actuel + p.commande_en_cours  # stock disponible + à venir
    a_commander = position <= rop and eoq > 0
    jours = None if p.demande_moyenne_jour == 0 else round(p.stock_actuel / p.demande_moyenne_jour, 1)
    return ReapproResultat(
        id_produit=p.id_produit,
        id_entrepot=p.id_entrepot,
        stock_securite=math.ceil(ss),
        seuil_reappro=math.ceil(rop),
        quantite_economique=math.ceil(eoq),
        position_stock=round(position, 2),
        jours_avant_rupture=jours,
        a_commander=a_commander,
        quantite_a_commander=math.ceil(eoq) if a_commander else 0,
    )
