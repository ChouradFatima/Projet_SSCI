"""Tests des solveurs (naïf et OR-Tools)."""

from datetime import datetime

from app.db.seed import donnees_demo
from app.schemas.vrp_schemas import CommandeIn, VehiculeIn
from app.services.distance_service import matrice_haversine
from app.services.indicators_service import calculer_indicateurs, evaluer_route
from app.services.naive_solver import resoudre_naif
from app.services.ortools_solver import resoudre_ortools
from app.services.selection_service import selectionner


def _demo():
    req = donnees_demo()
    sel = selectionner(req)
    pts = [(req.depot.latitude, req.depot.longitude)] + [(c.latitude, c.longitude) for c in sel.commandes]
    dist, duree = matrice_haversine(pts)
    return req, sel, dist, duree


def test_naif_respecte_capacites_et_sert_tout():
    _, sel, _, _ = _demo()
    routes, non = resoudre_naif(sel.commandes, sel.vehicules)
    assert non == []
    poids = {i: c.poids_total for i, c in enumerate(sel.commandes, start=1)}
    for r in routes:
        assert sum(poids[n] for n in r.noeuds) <= r.capacite
    assert sorted(n for r in routes for n in r.noeuds) == list(poids)


def test_naif_commande_trop_lourde_non_affectee():
    cmds = [CommandeIn(id_commande=1, poids_total=50, latitude=33.5, longitude=-7.5)]
    vehs = [VehiculeIn(id_vehicule=1, capacite=10, cout_km=1)]
    routes, non = resoudre_naif(cmds, vehs)
    assert routes == [] and non == [1]


def test_ortools_capacite_et_couverture():
    _, sel, dist, _ = _demo()
    routes, non = resoudre_ortools(sel.commandes, sel.vehicules, dist, temps_limite_s=1)
    assert non == []
    poids = {i: c.poids_total for i, c in enumerate(sel.commandes, start=1)}
    for r in routes:
        assert sum(poids[n] for n in r.noeuds) <= r.capacite
    assert sorted(n for r in routes for n in r.noeuds) == list(poids)


def test_ortools_pas_pire_que_naif():
    req, sel, dist, duree = _demo()
    depart = datetime(2026, 1, 1, 8)
    naif, _ = resoudre_naif(sel.commandes, sel.vehicules)
    opt, _ = resoudre_ortools(sel.commandes, sel.vehicules, dist, temps_limite_s=2)
    cout_naif = calculer_indicateurs([evaluer_route(r, sel.commandes, dist, duree, depart, "INITIALE") for r in naif])["cout_total"]
    cout_opt = calculer_indicateurs([evaluer_route(r, sel.commandes, dist, duree, depart, "OPTIMISEE") for r in opt])["cout_total"]
    assert cout_opt <= cout_naif + 1e-6


def test_fenetre_horaire_attente_et_retard():
    from datetime import timedelta
    from app.services.types import Route

    depart = datetime(2026, 1, 1, 8)
    cmds = [
        CommandeIn(id_commande=1, poids_total=10, latitude=33.6, longitude=-7.6,
                   debut_fenetre=datetime(2026, 1, 1, 9), fin_fenetre=datetime(2026, 1, 1, 10)),
        CommandeIn(id_commande=2, poids_total=10, latitude=33.7, longitude=-7.7,
                   debut_fenetre=datetime(2026, 1, 1, 8), fin_fenetre=datetime(2026, 1, 1, 8, 1)),
    ]
    dist, duree = matrice_haversine([(33.5731, -7.5898), (33.6, -7.6), (33.7, -7.7)])
    t = evaluer_route(Route(1, 100, 1.0, [1, 2]), cmds, dist, duree, depart, "INITIALE")
    assert t.etapes[0].heure_arrivee == datetime(2026, 1, 1, 9)  # a attendu l'ouverture
    assert t.etapes[0].respecte_fenetre is True
    assert t.etapes[1].respecte_fenetre is False  # arrive trop tard
    assert calculer_indicateurs([t])["taux_respect_fenetres"] == 50.0


def test_selection_sans_vehicule_disponible():
    import pytest

    req = donnees_demo()
    for v in req.vehicules:
        v.disponible = False
    with pytest.raises(ValueError):
        selectionner(req)
