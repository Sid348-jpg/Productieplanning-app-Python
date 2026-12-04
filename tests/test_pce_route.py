# Tests voor PCE per route op het Dashboard (utils/pce_route.py).
# Kleine verzonnen voorbeeldorders, geen echte database.
import datetime as dt

from utils.pce import kleur_pce, toon_dagen, toon_pce
from utils.pce_route import (
    BROOTSEN, DRAAIEN, EMAG_EISELE, FREZEN, INBOEKEN, INVOER, MATERIAAL, VERTANDEN, WASSEN,
    AFPERSEN, bereken_routes, in_periode, route_van, routes_html, stap_van, totaal_pce,
)

STOP = dt.datetime(2026, 3, 4, 14, 0)  # woensdag


def op(plaats, bewerking, op_machine, wacht_voor=0.0, gaten=0.0):
    return {"plaats": plaats, "bewerking": bewerking, "op_machine": op_machine,
            "wacht_voor": wacht_voor, "gaten": gaten, "wacht": wacht_voor + gaten}


def order(nr, ops, voorloop1=0.0, voorloop2=0.0):
    bew = sum(o["bewerking"] for o in ops)
    door = sum(o["op_machine"] + o["wacht"] for o in ops) + voorloop1 + voorloop2
    return {"nr": nr, "ops": ops, "bewerking": bew, "doorlooptijd": door,
            "vooraf1": voorloop1, "vooraf2": voorloop2, "laatste_stop": STOP}


def test_stap_van_bewerkingsplaats():
    assert stap_van("DR004") == DRAAIEN
    assert stap_van("DR001") == EMAG_EISELE  # Emag
    assert stap_van("ZG003") == EMAG_EISELE  # Eisele
    assert stap_van("VT002") == VERTANDEN
    assert stap_van("BR001") == BROOTSEN
    assert stap_van("FR006") == FREZEN
    assert stap_van("WAS002") == WASSEN
    assert stap_van("AFPERS") == AFPERSEN
    assert stap_van("ZG002") is None  # Kasto: in geen route


def test_route_herkennen_aan_de_stappen():
    assert route_van({DRAAIEN, VERTANDEN, WASSEN}) == 1
    assert route_van({DRAAIEN, BROOTSEN, WASSEN}) == 2
    assert route_van({DRAAIEN, WASSEN}) == 3
    assert route_van({DRAAIEN}) == 3  # wassen niet geregistreerd: toch route 3
    assert route_van({FREZEN, WASSEN}) == 4
    assert route_van({FREZEN, AFPERSEN}) == 5
    assert route_van({EMAG_EISELE, WASSEN}) == 6
    assert route_van({WASSEN}) is None


def test_score_per_stap_en_route():
    # Route 3: draaien 60 min werk in 100 min (20 wachten + 80 machine), wassen 30 in 60
    o1 = order("1001/001", [op("DR004", 60, 80, wacht_voor=20), op("WAS001", 30, 40, wacht_voor=20)],
               voorloop1=100, voorloop2=200)
    routes = bereken_routes([o1], {"1001": dt.datetime(2026, 3, 5)})
    r = routes[3]
    assert r["orders"] == 1
    assert r["stappen"][DRAAIEN]["pce"] == 60.0
    assert r["stappen"][WASSEN]["pce"] == 50.0
    assert r["stappen"][WASSEN]["gem_wacht_voor"] == 20
    assert r["stappen"][INVOER]["gem_duur"] == 100
    assert r["stappen"][MATERIAAL]["gem_duur"] == 200
    # Route = alle bewerkingstijd / hele doorlooptijd: 90 / (100+60+300)
    assert round(r["pce"], 2) == round(90 / 460 * 100, 2)
    # Inboeken: wo 14:00 tot do 00:00 = rest van woensdag binnen het rooster (> 0)
    assert r["stappen"][INBOEKEN]["gem_duur"] > 0
    assert totaal_pce(routes) == r["pce"]


def test_ontbrekende_wastijd_wordt_geteld():
    o1 = order("1", [op("FR006", 50, 100), op("WAS001", 10, 20)])
    o2 = order("2", [op("FR007", 50, 100)])  # wassen niet gestart/gestopt
    routes = bereken_routes([o1, o2], {})
    assert routes[4]["orders"] == 2
    assert routes[4]["stappen"][WASSEN]["ontbreekt"] == 1
    assert routes[4]["stappen"][INBOEKEN]["ontbreekt"] == 2  # geen gereed-datums
    html = routes_html(routes, kleur_pce, toon_pce, toon_dagen)
    assert "1 van 2 orders zonder start/stop" in html
    assert "Route 4 · Frezen" in html


def test_periode_filter():
    oud = order("1", [op("DR004", 1, 1)])
    oud["laatste_stop"] = dt.datetime(2026, 1, 1)
    nieuw = order("2", [op("DR004", 1, 1)])
    nu = dt.datetime(2026, 3, 10)
    assert [o["nr"] for o in in_periode({"1": oud, "2": nieuw}, 30, nu)] == ["2"]
    assert len(in_periode({"1": oud, "2": nieuw}, 91, nu)) == 2
