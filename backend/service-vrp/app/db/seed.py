"""Données de test : dépôt, commandes, véhicules."""

from datetime import date, datetime, time

from app.schemas.vrp_schemas import OptimisationRequest


def donnees_demo() -> OptimisationRequest:
    """Scénario de démonstration autour de Casablanca : 1 dépôt, 12 commandes, 4 véhicules."""
    aujourdhui = date.today()

    def h(heure: int, minute: int = 0) -> datetime:
        return datetime.combine(aujourdhui, time(heure, minute))

    # (id, poids kg, latitude, longitude, début fenêtre, fin fenêtre, urgente)
    commandes = [
        (101, 120, 33.5890, -7.6038, h(8), h(12), False),   # Maarif
        (102, 80, 33.5950, -7.6180, None, None, False),     # Gauthier
        (103, 200, 33.5500, -7.6500, h(9), h(13), False),   # Hay Hassani
        (104, 150, 33.6100, -7.5300, None, None, True),     # Ain Sebaa
        (105, 60, 33.5400, -7.5700, h(8), h(11), False),    # Oulfa
        (106, 90, 33.6200, -7.4900, None, None, False),     # Mohammedia nord
        (107, 220, 33.5700, -7.5000, h(10), h(15), False),  # Bouskoura route
        (108, 130, 33.5300, -7.6100, None, None, False),    # Sidi Maarouf
        (109, 70, 33.6000, -7.6400, h(8), h(10), False),    # Ain Diab
        (110, 180, 33.5800, -7.5400, None, None, False),    # Ain Chock
        (111, 100, 33.5200, -7.5200, h(9), h(14), False),   # Lissasfa
        (112, 110, 33.6300, -7.5800, None, None, False),    # Sidi Bernoussi
    ]
    return OptimisationRequest.model_validate(
        {
            "depot": {"id_entrepot": 1, "latitude": 33.5731, "longitude": -7.5898},
            "commandes": [
                {
                    "id_commande": i,
                    "poids_total": p,
                    "latitude": la,
                    "longitude": lo,
                    "debut_fenetre": d,
                    "fin_fenetre": f,
                    "urgente": u,
                }
                for i, p, la, lo, d, f, u in commandes
            ],
            "vehicules": [
                {"id_vehicule": 1, "capacite": 500, "cout_km": 1.2, "disponible": True},
                {"id_vehicule": 2, "capacite": 500, "cout_km": 1.2, "disponible": True},
                {"id_vehicule": 3, "capacite": 800, "cout_km": 1.8, "disponible": True},
                {"id_vehicule": 4, "capacite": 300, "cout_km": 0.9, "disponible": True},
            ],
            "heure_depart": h(8),
        }
    )
