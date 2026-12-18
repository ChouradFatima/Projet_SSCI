from enum import Enum


class StatutCommande(str, Enum):
    EN_ATTENTE = "EN_ATTENTE"
    CONFIRMEE = "CONFIRMEE"
    EN_PREPARATION = "EN_PREPARATION"
    EXPEDIEE = "EXPEDIEE"
    LIVREE = "LIVREE"
    ANNULEE = "ANNULEE"


# Cycle de vie autorisé (à aligner avec la définition des statuts de la Personne 3).
TRANSITIONS_AUTORISEES = {
    StatutCommande.EN_ATTENTE: {StatutCommande.CONFIRMEE, StatutCommande.ANNULEE},
    StatutCommande.CONFIRMEE: {StatutCommande.EN_PREPARATION, StatutCommande.ANNULEE},
    StatutCommande.EN_PREPARATION: {StatutCommande.EXPEDIEE, StatutCommande.ANNULEE},
    StatutCommande.EXPEDIEE: {StatutCommande.LIVREE},
    StatutCommande.LIVREE: set(),
    StatutCommande.ANNULEE: set(),
}

# Statuts dans lesquels le stock est encore réservé (et donc à libérer en cas d'annulation).
STATUTS_AVEC_RESERVATION = {
    StatutCommande.EN_ATTENTE,
    StatutCommande.CONFIRMEE,
    StatutCommande.EN_PREPARATION,
}
