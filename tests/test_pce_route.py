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
    assert "1 van 2 zonder start/stop" in html
    assert "Route 4 · Frezen" in html


def test_periode_filter():
    oud = order("1", [op("DR004", 1, 1)])
    oud["laatste_stop"] = dt.datetime(2026, 1, 1)
    nieuw = order("2", [op("DR004", 1, 1)])
    nu = dt.datetime(2026, 3, 10)
    assert [o["nr"] for o in in_periode({"1": oud, "2": nieuw}, 30, nu)] == ["2"]
    assert len(in_periode({"1": oud, "2": nieuw}, 91, nu)) == 2


# ---------- Alleen complete orders in PCE per route ----------
def test_stap_heet_wachten_op_materiaal():
    assert MATERIAAL == "Wachten op materiaal"


def test_complete_order_volgens_bemet_route():
    from utils.pce_route import geplande_plaatsen, is_compleet, splits_compleet

    routes = [{"po": "1001/001", "ops": [{"plaats": "DR004"}, {"plaats": "WAS001"},
                                         {"plaats": "CONT01"}, {"plaats": "ASS01"}]}]
    gepland = geplande_plaatsen(routes)
    assert gepland == {"1001/001": {"DR004", "WAS001"}}  # zonder Controle en Assemblage
    gereed = {"1001": dt.datetime(2026, 3, 5)}
    heel = order("1001/001", [op("DR004", 60, 80), op("WAS001", 30, 40)])
    half = order("1001/001", [op("DR004", 60, 80)])  # wassen niet ingevuld
    assert is_compleet(heel, gepland, gereed)
    assert not is_compleet(half, gepland, gereed)
    assert not is_compleet(heel, gepland, {})  # nog niet productie gereed (Inboeken)
    assert splits_compleet([heel, half], gepland, gereed) == ([heel], 1)


def test_complete_order_zonder_bemet_route_volgt_de_routestappen():
    from utils.pce_route import is_compleet, splits_compleet

    gereed = {"7": dt.datetime(2026, 3, 5), "8": dt.datetime(2026, 3, 5)}
    route1 = order("7", [op("DR004", 60, 80), op("VT002", 30, 40), op("WAS001", 10, 20)])
    zonder_wassen = order("8", [op("DR004", 60, 80), op("VT002", 30, 40)])
    assert is_compleet(route1, {}, gereed)
    assert not is_compleet(zonder_wassen, {}, gereed)
    # Order zonder route (alleen Kasto) telt niet als 'niet compleet'
    kasto = order("9", [op("ZG002", 10, 20)])
    assert splits_compleet([route1, zonder_wassen, kasto], {}, gereed) == ([route1], 1)


def test_dashboard_toont_alleen_complete_orders(monkeypatch):
    from pathlib import Path

    import streamlit as st
    from streamlit.testing.v1 import AppTest

    import utils.pce as pce
    import utils.pce_route as pr
    from tests.nep_supabase import NepSupabase

    nu = dt.datetime.now()
    heel = order("7", [op("DR004", 60, 80), op("WAS001", 10, 20)], voorloop1=30, voorloop2=60)
    half = order("8", [op("DR004", 60, 80)])
    for po in (heel, half):
        po["laatste_stop"] = nu - dt.timedelta(days=2)
    monkeypatch.setattr(pce, "bereken_pce", lambda *a, **k: {"7": heel, "8": half})
    monkeypatch.setattr(pr, "productie_gereed_datums", lambda: {"7": nu, "8": nu})
    st.cache_data.clear()
    pagina = str(Path(__file__).resolve().parent.parent / "paginas" / "dashboard.py")
    at = AppTest.from_file(pagina, default_timeout=60)
    at.session_state["supabase"] = NepSupabase({"gegevens": []})
    at.session_state["is_beheerder"] = False
    at.run()
    assert not at.exception
    assert not any("kon niet worden geladen" in i.value for i in at.info)
    html = " ".join(h.proto.body for h in at.get("html"))
    assert "Wachten op materiaal" in html and "Materiaal bestellen" not in html
    assert "1 orders" in html  # alleen de complete order in route 3
    assert any("1 orders in deze periode nog niet compleet" in c.value for c in at.caption)
    st.cache_data.clear()


# ---------- Parkeerplaatsen als stap ----------

def test_parkeerplaatsen_staan_in_de_routes():
    from utils.pce_route import GEREED_PRODUCT, PARK_VERTANDEN, PARK_WASSEN, ROUTES
    route1 = ROUTES[0]["stappen"]
    assert route1.index(PARK_VERTANDEN) == route1.index(VERTANDEN) - 1
    assert route1.index(PARK_WASSEN) == route1.index(WASSEN) - 1
    assert route1.index(GEREED_PRODUCT) == route1.index(INBOEKEN) - 1
    assert PARK_WASSEN not in ROUTES[4]["stappen"]  # route 5: geen wassen


def test_duur_op_parkeerplaats_per_order():
    from utils.pce_route import GEREED_PRODUCT, PARK_WASSEN, plek_duren
    historie = [  # verzonnen plaatsingen (UTC), op een werkdag
        {"po_nummer": "1001", "locatie": "WAS001-1",
         "bijgewerkt": "2026-03-04T08:00:00+00:00", "weggehaald_op": "2026-03-04T09:00:00+00:00"},
        {"po_nummer": "1001", "locatie": "GIET-2",  # tweede bak: van eerste plaatsen tot laatste weghalen
         "bijgewerkt": "2026-03-04T08:30:00+00:00", "weggehaald_op": "2026-03-04T09:30:00+00:00"},
        {"po_nummer": "1001", "locatie": "GEREED-1",
         "bijgewerkt": "2026-03-04T10:00:00+00:00", "weggehaald_op": None},  # staat er nog: telt niet
        {"po_nummer": "", "locatie": "WAS001-2",
         "bijgewerkt": "2026-03-04T08:00:00+00:00", "weggehaald_op": "2026-03-04T09:00:00+00:00"},
    ]
    duren = plek_duren(historie)
    assert set(duren) == {"1001"}
    assert duren["1001"][PARK_WASSEN] > 0
    assert GEREED_PRODUCT not in duren["1001"]

    o1 = order("1001/001", [op("DR004", 60, 80, wacht_voor=20), op("WAS001", 30, 40, wacht_voor=20)])
    routes = bereken_routes([o1], {}, duren_op_plek={"1001": {PARK_WASSEN: 45.0}})
    s = routes[3]["stappen"][PARK_WASSEN]
    assert s["aantal"] == 1 and s["gem_duur"] == 45.0
    html = routes_html(routes, kleur_pce, toon_pce, toon_dagen)
    assert "Parkeerplaats wassen" in html and "gem. op plek" in html


def test_parkeertijd_bij_ordernummer_met_schuine_streep():
    from utils.pce_route import PARK_WASSEN, plek_duren
    duren = plek_duren([
        {"po_nummer": "1001/010", "locatie": "WAS001-1",
         "bijgewerkt": "2026-03-04T08:00:00+00:00", "weggehaald_op": "2026-03-04T09:00:00+00:00"},
        {"po_nummer": "1001/020", "locatie": "WAS001-2",  # stap van dezelfde order
         "bijgewerkt": "2026-03-04T08:30:00+00:00", "weggehaald_op": "2026-03-04T09:30:00+00:00"},
    ])
    assert set(duren) == {"1001"}
    # Zo geeft bereken_pce de order: nr zonder "/", de volledige nummers apart
    o = order("1001", [op("DR004", 60, 80, wacht_voor=20), op("WAS001", 30, 40, wacht_voor=20)])
    o["nummers"] = ["1001/010", "1001/020"]
    s = bereken_routes([o], {}, duren_op_plek=duren)[3]["stappen"][PARK_WASSEN]
    assert s["aantal"] == 1 and s["gem_duur"] == duren["1001"][PARK_WASSEN] > 0
