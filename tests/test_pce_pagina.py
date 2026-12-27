# Rooktest voor de PCE-pagina (paginas/pce.py) met een order met inkoopdatums.
# De berekening wordt nagebootst, zodat er geen echte database nodig is.
import datetime as dt
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import utils.pce as pce

PAGINA = str(Path(__file__).resolve().parent.parent / "paginas" / "pce.py")


def nep_order(met_inkoop):
    start = dt.datetime(2026, 3, 9, 8, 0)
    op = {
        "nr": "100/001", "plaats": "DR004", "artikel": "ART1", "bewerking": 60.0,
        "op_machine": 105.0, "wacht": 1500.0, "gaten": 0.0,
        "eerste_start": start, "laatste_stop": start + dt.timedelta(hours=2), "runs": [],
    }
    inkoop = {
        "inkoop_besteld": dt.datetime(2026, 3, 3), "materiaal_klaar": dt.datetime(2026, 3, 5),
        "verwacht": dt.datetime(2026, 3, 5), "ontvangen": None, "leverancier": "Staal & Co",
    }
    po = {
        "nr": "100/001", "artikel": "ART1", "ops": [op],
        "inproductiedatum": dt.datetime(2026, 3, 2), "echte_invoerdatum": None,
        "invoerdatum": dt.datetime(2026, 3, 2), "startbron": "InProductieDatum",
        "inkoop": inkoop if met_inkoop else None,
        "voorbereiding_bron": "Inkoop" if met_inkoop else "Standaard",
        "met_invoerdatum": True, "vooraf1": 885.0, "vooraf2": 1770.0, "voorloop": 2655.0,
        "laatste_stop": op["laatste_stop"], "bewerking": 60.0, "op_machine": 105.0, "wacht": 1500.0,
    }
    po["doorlooptijd"] = po["voorloop"] + po["wacht"] + po["op_machine"]
    po["pce"] = po["bewerking"] / po["doorlooptijd"] * 100
    return {"100/001": po}


@pytest.mark.parametrize("met_inkoop", [True, False])
def test_pce_pagina_laadt_zonder_fouten(monkeypatch, met_inkoop):
    monkeypatch.setattr(pce, "bereken_pce", lambda *a, **k: nep_order(met_inkoop))
    app = AppTest.from_file(PAGINA, default_timeout=30)
    app.run()
    app.selectbox(key="pce_periode").set_value("alles").run()
    assert not app.exception, app.exception

    # Volledige tijdlijn van de order openen
    app.toggle(key="pce_tijdlijn_100/001").set_value(True).run()
    assert not app.exception, app.exception
    tekst = "\n".join(str(e.proto) for e in app.get("html"))
    if met_inkoop:
        assert "Wachten op materiaal" in tekst
        assert "Levertijd materiaal" not in tekst
        assert "Inkoop besteld" in tekst
        assert "Staal &amp; Co" in tekst  # leverancier veilig weergegeven
    else:
        assert "Wachten op materiaal (standaard)" in tekst
        assert "Inkoop besteld" not in tekst


def test_wachten_op_materiaal_telt_als_wachttijd(monkeypatch):
    from utils.pce import toon_dagen

    monkeypatch.setattr(pce, "bereken_pce", lambda *a, **k: nep_order(True))
    app = AppTest.from_file(PAGINA, default_timeout=30)
    app.run()
    app.selectbox(key="pce_periode").set_value("alles").run()
    assert not app.exception, app.exception
    kop = app.expander[0].label
    # wachttijd van de stap (1500) + wachten op materiaal (1770)
    assert f"wachttijd {toon_dagen(1500.0 + 1770.0)}" in kop


def test_route_wordt_getoond(monkeypatch):
    monkeypatch.setattr(pce, "bereken_pce", lambda *a, **k: nep_order(True))
    app = AppTest.from_file(PAGINA, default_timeout=30)
    app.run()
    app.selectbox(key="pce_periode").set_value("alles").run()
    assert not app.exception, app.exception
    tekst = "\n".join(str(e.proto) for e in app.get("html"))
    assert "Route 3 · Draaien" in tekst  # DR004 = draaien


@pytest.mark.parametrize("periode", ["alles", "maand"])
def test_pce_pagina_toont_tijd_op_parkeerplaatsen(monkeypatch, periode):
    from utils import stelling_opslag
    import utils.vrije_dagen as vrije_dagen

    nu = dt.datetime.now(dt.timezone.utc)
    rijen = [{"locatie": "GIET-1", "po_nummer": "100/001", "artikelnummer": "ART1",
              "bijgewerkt": (nu - dt.timedelta(days=2)).isoformat(), "weggehaald_op": None}]
    monkeypatch.setattr(pce, "bereken_pce", lambda *a, **k: nep_order(True))
    monkeypatch.setattr(stelling_opslag, "historie", lambda: rijen)
    monkeypatch.setattr(vrije_dagen, "laad_vrije_dagen", lambda *a, **k: set())
    app = AppTest.from_file(PAGINA, default_timeout=30)
    app.run()
    app.selectbox(key="pce_periode").set_value(periode).run()
    app.toggle(key="pce_parkeren").set_value(True).run()
    assert not app.exception, app.exception
    tabel = app.dataframe[0].value
    assert list(tabel["Plek"]) == ["Parkeerplaats wassen"]
    assert list(tabel["Staat er nu"]) == [1]


def test_week_grafiek_is_een_plaatje_met_staven(monkeypatch):
    """Losse SVG wordt door st.html weggehaald; de grafiek moet dus als plaatje op de pagina staan."""
    import base64
    import re
    import xml.etree.ElementTree as ET

    orders = nep_order(True)
    orders["100/001"]["laatste_stop"] = dt.datetime.now()
    monkeypatch.setattr(pce, "bereken_pce", lambda *a, **k: orders)
    app = AppTest.from_file(PAGINA, default_timeout=30).run()
    assert not app.exception, app.exception
    grafiek = next(h.value for h in app.get("html") if "PCE per week" in h.value)
    assert "<svg" not in grafiek
    svg = base64.b64decode(re.search(r"base64,([^']+)'", grafiek).group(1)).decode("utf-8")
    ET.fromstring(svg)  # geldig plaatje
    assert svg.count("<rect") == 12 and svg.count("%</text>") == 1
