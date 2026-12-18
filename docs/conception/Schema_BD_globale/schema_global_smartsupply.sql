CREATE SCHEMA IF NOT EXISTS authentification;

CREATE TABLE authentification.role (
    id_role      INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    libelle      VARCHAR(30)  NOT NULL UNIQUE,
    description  VARCHAR(200)
);

CREATE TABLE authentification.utilisateur (
    id_utilisateur     INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    nom                VARCHAR(100) NOT NULL,
    email              VARCHAR(100) NOT NULL UNIQUE,
    mot_de_passe_hash  VARCHAR(255) NOT NULL,
    actif              BOOLEAN      NOT NULL DEFAULT TRUE,
    date_creation      TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    id_role            INTEGER      NOT NULL REFERENCES authentification.role (id_role)
);

CREATE TABLE authentification.reinitialisation_mdp (
    id_reinitialisation  INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    jeton_hash           VARCHAR(255) NOT NULL UNIQUE,
    date_expiration      TIMESTAMP    NOT NULL DEFAULT (CURRENT_TIMESTAMP + INTERVAL '30 minutes'),
    utilise              BOOLEAN      NOT NULL DEFAULT FALSE,
    id_utilisateur       INTEGER      NOT NULL REFERENCES authentification.utilisateur (id_utilisateur) ON DELETE CASCADE
);

CREATE INDEX idx_utilisateur_role ON authentification.utilisateur (id_role);
CREATE INDEX idx_reinit_utilisateur ON authentification.reinitialisation_mdp (id_utilisateur);

INSERT INTO authentification.role (libelle, description) VALUES
    ('ADMINISTRATEUR',         'Gère les comptes, les rôles et les droits d''accès'),
    ('COMMERCIAL',             'Crée, modifie et confirme les commandes de ses clients'),
    ('RESPONSABLE_LOGISTIQUE', 'Prépare les commandes et planifie les livraisons'),
    ('RESPONSABLE_STOCK',      'Suit les stocks et les réapprovisionnements'),
    ('RESPONSABLE_ACHATS',     'Gère les fournisseurs et les commandes fournisseurs'),
    ('RESPONSABLE_FINANCIER',  'Suit les factures, échéances et la trésorerie'),
    ('TRANSPORTEUR',           'Consulte et met à jour ses livraisons'),
    ('FOURNISSEUR',            'Consulte les commandes d''achat');

CREATE SCHEMA IF NOT EXISTS commandes;

CREATE TABLE commandes.client (
    id_client      INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    nom            VARCHAR(100) NOT NULL,
    region         VARCHAR(50)  NOT NULL,
    adresse        VARCHAR(200) NOT NULL,
    segment        VARCHAR(30)  NOT NULL,
    telephone      VARCHAR(20),
    email          VARCHAR(100) UNIQUE,
    id_commercial  INTEGER
);

CREATE TABLE commandes.commande_client (
    id_commande    INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    date_commande  DATE          NOT NULL DEFAULT CURRENT_DATE,
    statut         VARCHAR(20)   NOT NULL DEFAULT 'EN_ATTENTE'
                   CHECK (statut IN ('EN_ATTENTE','CONFIRMEE','EN_PREPARATION','EXPEDIEE','LIVREE','ANNULEE')),
    montant_total  DECIMAL(12,2) NOT NULL DEFAULT 0 CHECK (montant_total >= 0),
    id_client      INTEGER       NOT NULL REFERENCES commandes.client (id_client)
);

CREATE TABLE commandes.ligne_commande (
    id_ligne       INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    quantite       INTEGER       NOT NULL CHECK (quantite > 0),
    prix_unitaire  DECIMAL(12,2) NOT NULL CHECK (prix_unitaire >= 0),
    id_commande    INTEGER       NOT NULL REFERENCES commandes.commande_client (id_commande) ON DELETE CASCADE,
    id_produit     INTEGER       NOT NULL
);

CREATE TABLE commandes.historique_statut (
    id_historique    INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    ancien_statut    VARCHAR(20),
    nouveau_statut   VARCHAR(20) NOT NULL,
    date_changement  TIMESTAMP   NOT NULL DEFAULT CURRENT_TIMESTAMP,
    id_commande      INTEGER     NOT NULL REFERENCES commandes.commande_client (id_commande) ON DELETE CASCADE,
    id_utilisateur   INTEGER     NOT NULL
);

CREATE INDEX idx_cmd_client     ON commandes.commande_client (id_client);
CREATE INDEX idx_cmd_statut     ON commandes.commande_client (statut);
CREATE INDEX idx_client_comm    ON commandes.client (id_commercial);
CREATE INDEX idx_ligne_cmd      ON commandes.ligne_commande (id_commande);
CREATE INDEX idx_hist_cmd       ON commandes.historique_statut (id_commande);

CREATE SCHEMA IF NOT EXISTS stocks;

CREATE TABLE stocks.produit (
    id_produit   INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    reference    VARCHAR(50)   NOT NULL UNIQUE,
    nom          VARCHAR(150)  NOT NULL,
    categorie    VARCHAR(50),
    prix         DECIMAL(12,2) NOT NULL CHECK (prix >= 0),
    poids        DECIMAL(10,3) CHECK (poids >= 0),
    volume       DECIMAL(10,3) CHECK (volume >= 0),
    seuil_stock  INTEGER       NOT NULL DEFAULT 0 CHECK (seuil_stock >= 0)
);

CREATE TABLE stocks.entrepot (
    id_entrepot   INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    nom_entrepot  VARCHAR(100) NOT NULL,
    localisation  VARCHAR(200) NOT NULL,
    capacite      INTEGER      CHECK (capacite >= 0),
    latitude      DECIMAL(9,6),
    longitude     DECIMAL(9,6)
);

CREATE TABLE stocks.stock (
    id_stock             INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    quantite_disponible  INTEGER   NOT NULL DEFAULT 0 CHECK (quantite_disponible >= 0),
    stock_securite       INTEGER   NOT NULL DEFAULT 0 CHECK (stock_securite >= 0),
    seuil_reappro        INTEGER   NOT NULL DEFAULT 0 CHECK (seuil_reappro >= 0),
    date_maj             TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    id_produit           INTEGER   NOT NULL REFERENCES stocks.produit (id_produit),
    id_entrepot          INTEGER   NOT NULL REFERENCES stocks.entrepot (id_entrepot),
    CONSTRAINT uq_stock_produit_entrepot UNIQUE (id_produit, id_entrepot)
);

CREATE TABLE stocks.transfert_stock (
    id_transfert             INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    quantite                 INTEGER     NOT NULL CHECK (quantite > 0),
    date_demande             TIMESTAMP   NOT NULL DEFAULT CURRENT_TIMESTAMP,
    statut                   VARCHAR(20) NOT NULL DEFAULT 'DEMANDE'
                             CHECK (statut IN ('DEMANDE','EN_COURS','TERMINE','ANNULE')),
    id_produit               INTEGER     NOT NULL REFERENCES stocks.produit (id_produit),
    id_entrepot_source       INTEGER     NOT NULL REFERENCES stocks.entrepot (id_entrepot),
    id_entrepot_destination  INTEGER     NOT NULL REFERENCES stocks.entrepot (id_entrepot),
    CONSTRAINT ck_transfert_entrepots CHECK (id_entrepot_source <> id_entrepot_destination)
);

CREATE TABLE stocks.mouvement_stock (
    id_mouvement    INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    type_mouvement  VARCHAR(20) NOT NULL
                    CHECK (type_mouvement IN ('ENTREE','SORTIE','RESERVATION','TRANSFERT','AJUSTEMENT')),
    quantite        INTEGER     NOT NULL CHECK (quantite > 0),
    date_mouvement  TIMESTAMP   NOT NULL DEFAULT CURRENT_TIMESTAMP,
    id_stock        INTEGER     NOT NULL REFERENCES stocks.stock (id_stock),
    id_transfert    INTEGER     REFERENCES stocks.transfert_stock (id_transfert)
);

CREATE TABLE stocks.alerte_rupture (
    id_alerte            INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    niveau_risque        VARCHAR(10) NOT NULL CHECK (niveau_risque IN ('FAIBLE','MOYEN','ELEVE','CRITIQUE')),
    date_detection       TIMESTAMP   NOT NULL DEFAULT CURRENT_TIMESTAMP,
    jours_avant_rupture  INTEGER     CHECK (jours_avant_rupture >= 0),
    id_stock             INTEGER     NOT NULL REFERENCES stocks.stock (id_stock)
);

CREATE INDEX idx_stock_produit     ON stocks.stock (id_produit);
CREATE INDEX idx_stock_entrepot    ON stocks.stock (id_entrepot);
CREATE INDEX idx_mvt_stock         ON stocks.mouvement_stock (id_stock);
CREATE INDEX idx_alerte_stock      ON stocks.alerte_rupture (id_stock);

CREATE SCHEMA IF NOT EXISTS approvisionnements;

CREATE TABLE approvisionnements.fournisseur (
    id_fournisseur         INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    ice                    VARCHAR(15)  NOT NULL UNIQUE,
    nom                    VARCHAR(150) NOT NULL,
    email                  VARCHAR(150),
    telephone              VARCHAR(20),
    adresse                VARCHAR(255),
    ville                  VARCHAR(100),
    region                 VARCHAR(100),
    delai_livraison_jours  INTEGER      CHECK (delai_livraison_jours >= 0),
    conditions_paiement    VARCHAR(255),
    fiabilite              DECIMAL(5,2) CHECK (fiabilite BETWEEN 0 AND 100),
    statut                 VARCHAR(20)  NOT NULL DEFAULT 'ACTIF'
                           CHECK (statut IN ('ACTIF','SUSPENDU','INACTIF'))
);

CREATE TABLE approvisionnements.contrat (
    id_contrat              INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    reference               VARCHAR(50)  NOT NULL UNIQUE,
    objet                   VARCHAR(255) NOT NULL,
    date_signature          DATE,
    lieu_signature          VARCHAR(100),
    devise                  CHAR(3)      NOT NULL DEFAULT 'MAD',
    signataire_fournisseur  VARCHAR(150),
    signataire_societe      VARCHAR(150),
    date_debut              DATE         NOT NULL,
    date_fin                DATE         NOT NULL,
    delai_paiement_jours    INTEGER      NOT NULL DEFAULT 30,
    conditions_paiement     VARCHAR(255),
    chemin_document_pdf     VARCHAR(255),
    id_fournisseur          INTEGER      NOT NULL REFERENCES approvisionnements.fournisseur (id_fournisseur),
    CONSTRAINT ck_contrat_dates CHECK (date_fin >= date_debut)
);

CREATE TABLE approvisionnements.produit_fournisseur (
    id_produit_fournisseur         INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    prix_achat                     DECIMAL(12,2) NOT NULL CHECK (prix_achat >= 0),
    delai_approvisionnement_jours  INTEGER       CHECK (delai_approvisionnement_jours >= 0),
    reference_fournisseur          VARCHAR(100),
    quantite_min_commande          INTEGER       NOT NULL DEFAULT 1 CHECK (quantite_min_commande > 0),
    disponible                     BOOLEAN       NOT NULL DEFAULT TRUE,
    id_fournisseur                 INTEGER       NOT NULL REFERENCES approvisionnements.fournisseur (id_fournisseur) ON DELETE CASCADE,
    id_produit                     INTEGER       NOT NULL,
    CONSTRAINT uq_produit_fournisseur UNIQUE (id_fournisseur, id_produit)
);

CREATE TABLE approvisionnements.commande_fournisseur (
    id_commande_fournisseur  INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    numero                   VARCHAR(50) NOT NULL UNIQUE,
    date_commande            DATE        NOT NULL DEFAULT CURRENT_DATE,
    date_livraison_prevue    DATE,
    statut                   VARCHAR(20) NOT NULL DEFAULT 'BROUILLON'
                             CHECK (statut IN ('BROUILLON','ENVOYEE','CONFIRMEE','REFUSEE','EXPEDIEE','EN_RETARD','LIVREE','ANNULEE')),
    id_fournisseur           INTEGER     NOT NULL REFERENCES approvisionnements.fournisseur (id_fournisseur),
    id_entrepot              INTEGER     NOT NULL,
    id_responsable_achats    INTEGER     NOT NULL,
    CONSTRAINT ck_cf_dates CHECK (date_livraison_prevue IS NULL OR date_livraison_prevue >= date_commande)
);

CREATE TABLE approvisionnements.ligne_commande_fournisseur (
    id_ligne                 INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    quantite_commandee       INTEGER       NOT NULL CHECK (quantite_commandee > 0),
    quantite_recue           INTEGER       NOT NULL DEFAULT 0 CHECK (quantite_recue >= 0),
    prix_unitaire            DECIMAL(12,2) NOT NULL CHECK (prix_unitaire >= 0),
    id_commande_fournisseur  INTEGER       NOT NULL REFERENCES approvisionnements.commande_fournisseur (id_commande_fournisseur) ON DELETE CASCADE,
    id_produit               INTEGER       NOT NULL,
    CONSTRAINT ck_ligne_recue CHECK (quantite_recue <= quantite_commandee)
);

CREATE INDEX idx_contrat_fournisseur ON approvisionnements.contrat (id_fournisseur);
CREATE INDEX idx_cf_fournisseur      ON approvisionnements.commande_fournisseur (id_fournisseur);
CREATE INDEX idx_lcf_commande        ON approvisionnements.ligne_commande_fournisseur (id_commande_fournisseur);

CREATE SCHEMA IF NOT EXISTS livraisons;

CREATE TABLE livraisons.transporteur (
    id_transporteur  INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    nom              VARCHAR(100) NOT NULL,
    telephone        VARCHAR(20),
    actif            BOOLEAN      NOT NULL DEFAULT TRUE,
    id_utilisateur   INTEGER      UNIQUE
);

CREATE TABLE livraisons.vehicule (
    id_vehicule      INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    immatriculation  VARCHAR(20)   NOT NULL UNIQUE,
    capacite_poids   DECIMAL(10,2) NOT NULL CHECK (capacite_poids > 0),
    capacite_volume  DECIMAL(10,2) NOT NULL CHECK (capacite_volume > 0),
    cout_par_km      DECIMAL(8,2)  NOT NULL CHECK (cout_par_km >= 0),
    disponible       BOOLEAN       NOT NULL DEFAULT TRUE,
    id_transporteur  INTEGER       NOT NULL REFERENCES livraisons.transporteur (id_transporteur)
);

CREATE TABLE livraisons.tournee (
    id_tournee       INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    date_tournee     DATE          NOT NULL,
    distance_totale  DECIMAL(10,2) CHECK (distance_totale >= 0),
    cout_total       DECIMAL(12,2) CHECK (cout_total >= 0),
    statut           VARCHAR(20)   NOT NULL DEFAULT 'PLANIFIEE'
                     CHECK (statut IN ('PLANIFIEE','EN_COURS','TERMINEE','ANNULEE')),
    id_vehicule      INTEGER       NOT NULL REFERENCES livraisons.vehicule (id_vehicule),
    id_entrepot      INTEGER       NOT NULL
);

CREATE TABLE livraisons.arret (
    id_arret      INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    ordre         INTEGER   NOT NULL CHECK (ordre > 0),
    heure_prevue  TIMESTAMP,
    heure_reelle  TIMESTAMP,
    fenetre_debut TIME,
    fenetre_fin   TIME,
    id_tournee    INTEGER   NOT NULL REFERENCES livraisons.tournee (id_tournee) ON DELETE CASCADE,
    CONSTRAINT uq_arret_ordre UNIQUE (id_tournee, ordre)
);

CREATE TABLE livraisons.livraison (
    id_livraison  INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    reference     VARCHAR(50)  NOT NULL UNIQUE,
    code_qr       VARCHAR(100) NOT NULL UNIQUE,
    adresse       VARCHAR(200) NOT NULL,
    date_prevue   DATE         NOT NULL,
    date_reelle   TIMESTAMP,
    statut        VARCHAR(20)  NOT NULL DEFAULT 'PLANIFIEE'
                  CHECK (statut IN ('PLANIFIEE','EN_COURS','LIVREE','ECHOUEE','REPORTEE')),
    id_arret      INTEGER      UNIQUE REFERENCES livraisons.arret (id_arret),
    id_commande   INTEGER      NOT NULL
);

CREATE TABLE livraisons.historique_livraison (
    id_historique    INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    ancien_statut    VARCHAR(20),
    nouveau_statut   VARCHAR(20) NOT NULL,
    date_changement  TIMESTAMP   NOT NULL DEFAULT CURRENT_TIMESTAMP,
    commentaire      TEXT,
    id_livraison     INTEGER     NOT NULL REFERENCES livraisons.livraison (id_livraison) ON DELETE CASCADE,
    id_utilisateur   INTEGER     NOT NULL
);

CREATE TABLE livraisons.incident_livraison (
    id_incident    INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    type_incident  VARCHAR(30) NOT NULL
                   CHECK (type_incident IN ('RETARD','CLIENT_ABSENT','ADRESSE_INTROUVABLE','COLIS_ENDOMMAGE','PANNE','AUTRE')),
    description    TEXT,
    date_incident  TIMESTAMP   NOT NULL DEFAULT CURRENT_TIMESTAMP,
    resolu         BOOLEAN     NOT NULL DEFAULT FALSE,
    id_livraison   INTEGER     NOT NULL REFERENCES livraisons.livraison (id_livraison) ON DELETE CASCADE
);

CREATE INDEX idx_vehicule_transp   ON livraisons.vehicule (id_transporteur);
CREATE INDEX idx_tournee_vehicule  ON livraisons.tournee (id_vehicule);
CREATE INDEX idx_livraison_cmd     ON livraisons.livraison (id_commande);
CREATE INDEX idx_hist_livraison    ON livraisons.historique_livraison (id_livraison);
CREATE INDEX idx_incident_liv      ON livraisons.incident_livraison (id_livraison);

CREATE SCHEMA IF NOT EXISTS finance;

CREATE TABLE finance.facture (
    id_facture               INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    numero                   VARCHAR(50)   NOT NULL UNIQUE,
    type_facture             VARCHAR(12)   NOT NULL CHECK (type_facture IN ('CLIENT','FOURNISSEUR')),
    montant                  DECIMAL(12,2) NOT NULL CHECK (montant >= 0),
    date_emission            DATE          NOT NULL DEFAULT CURRENT_DATE,
    date_echeance            DATE          NOT NULL,
    statut                   VARCHAR(20)   NOT NULL DEFAULT 'EMISE'
                             CHECK (statut IN ('EMISE','PARTIELLEMENT_PAYEE','PAYEE','EN_RETARD','ANNULEE')),
    id_client                INTEGER,
    id_commande              INTEGER,
    id_fournisseur           INTEGER,
    id_commande_fournisseur  INTEGER,
    CONSTRAINT ck_facture_dates CHECK (date_echeance >= date_emission),
    CONSTRAINT ck_facture_type CHECK (
        (type_facture = 'CLIENT'      AND id_client IS NOT NULL      AND id_fournisseur IS NULL) OR
        (type_facture = 'FOURNISSEUR' AND id_fournisseur IS NOT NULL AND id_client IS NULL))
);

CREATE TABLE finance.paiement (
    id_paiement     INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    date_paiement   DATE          NOT NULL DEFAULT CURRENT_DATE,
    montant         DECIMAL(12,2) NOT NULL CHECK (montant > 0),
    simule          BOOLEAN       NOT NULL DEFAULT TRUE,
    id_facture      INTEGER       NOT NULL REFERENCES finance.facture (id_facture) ON DELETE CASCADE
);

CREATE TABLE finance.calendrier_tresorerie (
    id_calendrier  INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    date_debut     DATE          NOT NULL,
    date_fin       DATE          NOT NULL,
    solde_initial  DECIMAL(14,2) NOT NULL DEFAULT 0,
    CONSTRAINT ck_cal_dates CHECK (date_fin >= date_debut)
);

CREATE TABLE finance.flux_tresorerie (
    id_flux        INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    date_flux      DATE          NOT NULL,
    montant        DECIMAL(12,2) NOT NULL CHECK (montant >= 0),
    type_flux      VARCHAR(10)   NOT NULL CHECK (type_flux IN ('ENTREE','SORTIE')),
    id_calendrier  INTEGER       NOT NULL REFERENCES finance.calendrier_tresorerie (id_calendrier) ON DELETE CASCADE,
    id_facture     INTEGER       NOT NULL REFERENCES finance.facture (id_facture)
);

CREATE TABLE finance.decalage_tresorerie (
    id_decalage     INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    date_debut      DATE          NOT NULL,
    date_fin        DATE          NOT NULL,
    montant_besoin  DECIMAL(14,2) NOT NULL CHECK (montant_besoin > 0),
    id_calendrier   INTEGER       NOT NULL REFERENCES finance.calendrier_tresorerie (id_calendrier) ON DELETE CASCADE,
    CONSTRAINT ck_dec_dates CHECK (date_fin >= date_debut)
);

CREATE TABLE finance.scenario_financement (
    id_scenario          INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    type_scenario        VARCHAR(20)   NOT NULL CHECK (type_scenario IN ('AFFACTURAGE','CREDIT_COURT_TERME')),
    montant_finance      DECIMAL(14,2) NOT NULL CHECK (montant_finance > 0),
    duree_jours          INTEGER       NOT NULL CHECK (duree_jours > 0),
    hypotheses           TEXT,
    taux_interet_annuel  DECIMAL(5,2)  NOT NULL CHECK (taux_interet_annuel >= 0),
    taux_avance          DECIMAL(5,2),
    taux_commission      DECIMAL(5,2),
    frais_dossier        DECIMAL(12,2),
    id_decalage          INTEGER       NOT NULL REFERENCES finance.decalage_tresorerie (id_decalage) ON DELETE CASCADE
);

CREATE TABLE finance.facture_cedee (
    id_scenario  INTEGER NOT NULL REFERENCES finance.scenario_financement (id_scenario) ON DELETE CASCADE,
    id_facture   INTEGER NOT NULL REFERENCES finance.facture (id_facture),
    PRIMARY KEY (id_scenario, id_facture)
);

CREATE TABLE finance.recommandation (
    id_recommandation  INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    justification      TEXT        NOT NULL,
    date_proposition   TIMESTAMP   NOT NULL DEFAULT CURRENT_TIMESTAMP,
    date_decision      TIMESTAMP,
    statut             VARCHAR(20) NOT NULL DEFAULT 'PROPOSEE'
                       CHECK (statut IN ('PROPOSEE','VALIDEE','REJETEE')),
    id_scenario        INTEGER     NOT NULL REFERENCES finance.scenario_financement (id_scenario),
    id_responsable     INTEGER
);

CREATE INDEX idx_facture_client      ON finance.facture (id_client);
CREATE INDEX idx_facture_fournisseur ON finance.facture (id_fournisseur);
CREATE INDEX idx_facture_statut      ON finance.facture (statut);
CREATE INDEX idx_paiement_facture    ON finance.paiement (id_facture);
CREATE INDEX idx_flux_calendrier     ON finance.flux_tresorerie (id_calendrier);
CREATE INDEX idx_reco_scenario       ON finance.recommandation (id_scenario);
