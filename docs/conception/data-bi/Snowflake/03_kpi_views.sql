USE SCHEMA SMARTSUPPLY_DW.BI;
CREATE OR REPLACE VIEW V_CA_MENSUEL AS
SELECT d.annee, d.mois, SUM(f.montant_total) ca, SUM(f.cout_logistique) cout_logistique
FROM FAIT_COMMANDES f JOIN DIM_DATE d USING(id_date) GROUP BY 1,2;
CREATE OR REPLACE VIEW V_LIVRAISONS AS
SELECT e.localisation, AVG(f.delai) delai_moyen, AVG(f.cout_livraison) cout_moyen
FROM FAIT_LIVRAISONS f JOIN DIM_ENTREPOT e USING(id_entrepot) GROUP BY 1;
CREATE OR REPLACE VIEW V_STOCK AS
SELECT e.localisation, SUM(f.quantite_disponible) stock, AVG(f.taux_rupture) taux_rupture
FROM FAIT_STOCK f JOIN DIM_ENTREPOT e USING(id_entrepot) GROUP BY 1;
CREATE OR REPLACE VIEW V_TRANSPORT AS
SELECT t.nom_transporteur, SUM(f.distance_km) km, SUM(f.cout_transport) cout
FROM FAIT_TRANSPORT f JOIN DIM_TRANSPORTEUR t USING(id_transporteur) GROUP BY 1;
