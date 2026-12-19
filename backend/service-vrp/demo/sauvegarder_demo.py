from app.config import settings
from app.db import models
from app.db.database import SessionLocal, init_db
from app.db.seed import donnees_demo
from app.services.distance_service import calculer_matrice
from app.services.naive_solver import Commande, Vehicule, resoudre_naif
from app.services.ortools_solver import resoudre_ortools
from app.services.persistence_service import sauvegarder_tournees
from app.services.selection_service import selectionner

requete = donnees_demo()
selection = selectionner(requete)
points = [(requete.depot.latitude, requete.depot.longitude)] + [
    (c.latitude, c.longitude) for c in selection.commandes
]
km, minutes, _ = calculer_matrice(points)
distances = [[round(v * 1000) for v in ligne] for ligne in km]
durees = [[round(v * 60) for v in ligne] for ligne in minutes]
commandes = [Commande(c.id_commande, c.poids_total) for c in selection.commandes]
vehicules = [Vehicule(v.id_vehicule, v.capacite, v.cout_km) for v in selection.vehicules]

init_db()
with SessionLocal() as db:
    simulation = models.SimulationVRP(id_entrepot=requete.depot.id_entrepot)
    db.add(simulation)
    db.flush()
    tournees = resoudre_naif(commandes, vehicules, distances, durees) + resoudre_ortools(
        commandes, vehicules, distances, durees
    )
    sauvegarder_tournees(db, simulation.id_simulation_vrp, tournees, requete.heure_depart)
    simulation.statut = "TERMINEE"
    db.commit()
    print(f"Simulation {simulation.id_simulation_vrp} sauvegardée dans {settings.DATABASE_URL.split('@')[-1]}")
    print(
        f"{db.query(models.Tournee).filter_by(id_simulation_vrp=simulation.id_simulation_vrp).count()} tournées, "
        f"{db.query(models.EtapeTournee).count()} étapes"
    )
