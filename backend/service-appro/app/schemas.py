"""Validation des entrées / sorties (Pydantic)."""

from datetime import date
from enum import Enum
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, computed_field, model_validator


class StatutFournisseur(str, Enum):
    ACTIF = "ACTIF"
    SUSPENDU = "SUSPENDU"
    INACTIF = "INACTIF"


class StatutCommande(str, Enum):
    BROUILLON = "BROUILLON"
    ENVOYEE = "ENVOYEE"
    CONFIRMEE = "CONFIRMEE"
    REFUSEE = "REFUSEE"
    EXPEDIEE = "EXPEDIEE"
    EN_RETARD = "EN_RETARD"
    LIVREE = "LIVREE"
    ANNULEE = "ANNULEE"


# ------------------------------ Fournisseur ------------------------------
class FournisseurBase(BaseModel):
    ice: str = Field(pattern=r"^\d{15}$", description="Identifiant Commun de l'Entreprise (15 chiffres)")
    nom: str = Field(min_length=1, max_length=150)
    email: Optional[str] = Field(default=None, max_length=150, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    telephone: Optional[str] = Field(default=None, max_length=20)
    adresse: Optional[str] = Field(default=None, max_length=255)
    ville: Optional[str] = Field(default=None, max_length=100)
    region: Optional[str] = Field(default=None, max_length=100)
    delai_livraison_jours: Optional[int] = Field(default=None, ge=0)
    conditions_paiement: Optional[str] = Field(default=None, max_length=255)
    fiabilite: Optional[float] = Field(default=None, ge=0, le=100)
    statut: StatutFournisseur = StatutFournisseur.ACTIF


class FournisseurCreate(FournisseurBase):
    pass


class FournisseurUpdate(BaseModel):
    """Mise à jour partielle : seuls les champs envoyés sont modifiés."""

    ice: Optional[str] = Field(default=None, pattern=r"^\d{15}$")
    nom: Optional[str] = Field(default=None, min_length=1, max_length=150)
    email: Optional[str] = Field(default=None, max_length=150, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    telephone: Optional[str] = Field(default=None, max_length=20)
    adresse: Optional[str] = Field(default=None, max_length=255)
    ville: Optional[str] = Field(default=None, max_length=100)
    region: Optional[str] = Field(default=None, max_length=100)
    delai_livraison_jours: Optional[int] = Field(default=None, ge=0)
    conditions_paiement: Optional[str] = Field(default=None, max_length=255)
    fiabilite: Optional[float] = Field(default=None, ge=0, le=100)
    statut: Optional[StatutFournisseur] = None


class FournisseurOut(FournisseurBase):
    model_config = ConfigDict(from_attributes=True)

    id_fournisseur: int
    fiabilite: Optional[float] = None


# ------------------------------ Contrat ------------------------------
class ContratBase(BaseModel):
    reference: str = Field(min_length=1, max_length=50)
    objet: str = Field(min_length=1, max_length=255)
    date_signature: Optional[date] = None
    lieu_signature: Optional[str] = Field(default=None, max_length=100)
    devise: str = Field(default="MAD", pattern=r"^[A-Z]{3}$")
    signataire_fournisseur: Optional[str] = Field(default=None, max_length=150)
    signataire_societe: Optional[str] = Field(default=None, max_length=150)
    date_debut: date
    date_fin: date
    delai_paiement_jours: int = Field(default=30, ge=0)
    conditions_paiement: Optional[str] = Field(default=None, max_length=255)
    chemin_document_pdf: Optional[str] = Field(default=None, max_length=255)

    @model_validator(mode="after")
    def _dates_coherentes(self):
        if self.date_fin < self.date_debut:
            raise ValueError("date_fin doit être postérieure ou égale à date_debut")
        return self


class ContratCreate(ContratBase):
    id_fournisseur: int


class ContratUpdate(BaseModel):
    reference: Optional[str] = Field(default=None, min_length=1, max_length=50)
    objet: Optional[str] = Field(default=None, min_length=1, max_length=255)
    date_signature: Optional[date] = None
    lieu_signature: Optional[str] = Field(default=None, max_length=100)
    devise: Optional[str] = Field(default=None, pattern=r"^[A-Z]{3}$")
    signataire_fournisseur: Optional[str] = Field(default=None, max_length=150)
    signataire_societe: Optional[str] = Field(default=None, max_length=150)
    date_debut: Optional[date] = None
    date_fin: Optional[date] = None
    delai_paiement_jours: Optional[int] = Field(default=None, ge=0)
    conditions_paiement: Optional[str] = Field(default=None, max_length=255)
    chemin_document_pdf: Optional[str] = Field(default=None, max_length=255)


class ContratOut(ContratBase):
    model_config = ConfigDict(from_attributes=True)

    id_contrat: int
    id_fournisseur: int


# ------------------------- Commande fournisseur -------------------------
class LigneCreate(BaseModel):
    id_produit: int
    quantite_commandee: int = Field(gt=0)
    prix_unitaire: float = Field(ge=0)


class LigneOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_ligne: int
    id_produit: int
    quantite_commandee: int
    quantite_recue: int
    prix_unitaire: float


class CommandeFournisseurCreate(BaseModel):
    numero: Optional[str] = Field(default=None, max_length=50, description="Généré automatiquement si absent")
    date_commande: Optional[date] = None
    date_livraison_prevue: Optional[date] = None
    id_fournisseur: int
    id_entrepot: int
    id_responsable_achats: int
    lignes: list[LigneCreate] = Field(min_length=1)

    @model_validator(mode="after")
    def _produits_uniques(self):
        ids = [l.id_produit for l in self.lignes]
        if len(ids) != len(set(ids)):
            raise ValueError("Un produit ne peut apparaître qu'une fois dans la commande")
        return self


class CommandeFournisseurOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id_commande_fournisseur: int
    numero: str
    date_commande: date
    date_livraison_prevue: Optional[date]
    statut: StatutCommande
    id_fournisseur: int
    id_entrepot: int
    id_responsable_achats: int
    lignes: list[LigneOut]

    @computed_field
    @property
    def montant_total(self) -> float:
        return round(sum(l.quantite_commandee * l.prix_unitaire for l in self.lignes), 2)


class ChangementStatut(BaseModel):
    statut: StatutCommande


class LigneReception(BaseModel):
    id_ligne: int
    quantite_recue: int = Field(gt=0, description="Quantité reçue cette fois-ci (s'ajoute au déjà reçu)")


class ReceptionRequest(BaseModel):
    lignes: list[LigneReception] = Field(min_length=1)


# ------------------------------ Réapprovisionnement ------------------------------
class ProduitReappro(BaseModel):
    id_produit: int
    id_entrepot: Optional[int] = None
    demande_moyenne_jour: float = Field(ge=0, description="Demande moyenne par jour (unités)")
    ecart_type_demande_jour: float = Field(default=0, ge=0, description="Écart-type de la demande journalière")
    delai_reappro_jours: float = Field(gt=0, description="Délai fournisseur (jours)")
    stock_actuel: float = Field(default=0, ge=0)
    commande_en_cours: float = Field(default=0, ge=0, description="Quantité déjà commandée, pas encore reçue")
    cout_commande: float = Field(gt=0, description="Coût fixe de passation d'une commande (MAD)")
    cout_stockage_unitaire_annuel: float = Field(gt=0, description="Coût de possession d'une unité par an (MAD)")
    niveau_service: float = Field(default=0.95, gt=0.5, lt=1, description="Probabilité de ne pas tomber en rupture")


class ReapproRequest(BaseModel):
    produits: list[ProduitReappro] = Field(min_length=1)
    jours_par_an: int = Field(default=365, gt=0, le=366)


class ReapproResultat(BaseModel):
    id_produit: int
    id_entrepot: Optional[int]
    stock_securite: int
    seuil_reappro: int
    quantite_economique: int
    position_stock: float
    jours_avant_rupture: Optional[float]
    a_commander: bool
    quantite_a_commander: int


class ReapproResponse(BaseModel):
    resultats: list[ReapproResultat]
