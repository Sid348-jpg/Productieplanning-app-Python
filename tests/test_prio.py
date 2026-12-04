# Tests voor de prio van orders (utils/prio.py), de rode pil bij overgeslagen stappen en
# de pillen in de planning. Verzonnen voorbeeldartikelen en -orders, geen echte database.
from pathlib import Path

import pandas as pd

from utils.overgeslagen import overgeslagen_per_order
from utils.prio import (
    automatische_prio,
    automatische_prio_artikel,
    handmatige_prio,
    prio_per_order,
)
from utils.status import GEPLAND, GEREED, IN_PRODUCTIE

VOORRAAD = [
    {"artikelnummer": "P.LEEG", "voorraad": 0, "minimum": 10},
    {"artikelnummer": "P.ONDER", "voorraad": 4, "minimum": 10},
    {"artikelnummer": "P.OP", "voorraad": 10, "minimum": 10},
    {"artikelnummer": "P.BOVEN", "voorraad": 11, "minimum": 10},
    {"artikelnummer": "P.GEENMIN", "voorraad": 0, "minimum": 0},
]


def test_automatische_prio_op_voorraad_tegenover_minimum():
    assert automatische_prio(0, 10) == 1
    assert automatische_prio(-3, 10) == 1
    assert automatische_prio(4, 10) == 2
    assert automatische_prio(10, 10) == 3
    assert automatische_prio(11, 10) is None
    # Zonder minimumvoorraad geen prio
    assert automatische_prio(0, 0) is None
    assert automatische_prio(None, 10) is None
    assert automatische_prio_artikel("P.ONDER", VOORRAAD) == 2
    assert automatische_prio_artikel("P.ONBEKEND", VOORRAAD) is None


def _planning(regels):
    return pd.DataFrame(regels, columns=["productienummer", "artikel", "app_status"])


def test_prio_per_order_alleen_voor_orders_in_de_planning_die_niet_gereed_zijn():
    planning = _planning([
        ("100", "P.LEEG", GEPLAND),
        ("101", "P.ONDER", IN_PRODUCTIE),
        ("102", "P.OP", GEPLAND),
        ("103", "P.BOVEN", GEPLAND),
        ("104", "P.GEENMIN", GEPLAND),
        ("105", "P.LEEG", GEREED),  # alles gereed: geen prio
        ("106/001", "P.LEEG", GEREED),
        ("106/001", "P.LEEG", GEPLAND),  # nog een open bewerking: wel prio
    ])
    assert prio_per_order(planning, VOORRAAD, {}) == {"100": 1, "101": 2, "102": 3, "106": 1}


def test_aangepaste_prio_wint_en_0_is_geen_prio():
    planning = _planning([
        ("100", "P.LEEG", GEPLAND),
        ("103", "P.BOVEN", GEPLAND),
        ("101", "P.ONDER", GEPLAND),
    ])
    handmatig = handmatige_prio([
        {"productieordernr": "100", "prio": 3},
        {"productieordernr": "103/001", "prio": 1},  # ook boven minimum mag de beheerder
        {"productieordernr": "101", "prio": 0},
        {"productieordernr": "999", "prio": 7},  # ongeldig: genegeerd
    ])
    assert handmatig == {"100": 3, "103": 1, "101": 0}
    assert prio_per_order(planning, VOORRAAD, handmatig) == {"100": 3, "103": 1}


def test_overgeslagen_per_order():
    bevindingen = [
        {"nr": "900002", "plaats": "BR001"},
        {"nr": "900002/001", "plaats": "WAS002"},
        {"nr": "900002", "plaats": "BR001"},
    ]
    assert overgeslagen_per_order(bevindingen) == {"900002": ["BR001", "WAS002"]}


def test_pil_renderer_zet_kleuren_en_haalt_bolletje_weg():
    from utils.tabel_stijl import PIL_PRIO, PIL_STATUS, pil_renderer

    js = pil_renderer(PIL_STATUS).js_code
    assert "🟣 Gepland" in js and "textContent" in js and "innerHTML" not in js
    assert "#D0323A" in pil_renderer(PIL_PRIO).js_code


# ---------- Venster Order starten/stoppen: prio aanpassen (beheerder) ----------
def _venster():
    import streamlit as st

    from components.order_actie import bereid_voor, order_actie

    if "klaar" not in st.session_state:
        st.session_state.klaar = True
        bereid_voor()
    order_actie("300", "P.ONDER", "DR004")


def _open_venster(db, beheerder):
    from streamlit.testing.v1 import AppTest

    import streamlit as st

    st.cache_data.clear()
    at = AppTest.from_function(_venster, default_timeout=30)
    at.session_state["supabase"] = db
    at.session_state["is_beheerder"] = beheerder
    at.run()
    assert not at.exception, at.exception
    return at


def _db(prio_regels=None):
    from tests.nep_supabase import NepSupabase

    week = [{"productienummer": "300", "plaats": "DR004", "artikel": "P.ONDER",
             "startTheoretisch": "02-03-2026"}]
    return NepSupabase({
        "gegevens": [
            {"naam": "weekbezetting", "data": week, "bijgewerkt": "2026-03-01T00:00:00+00:00"},
            {"naam": "voorraad", "data": VOORRAAD, "bijgewerkt": "2026-03-01T00:00:00+00:00"},
        ],
        "order_starts": [],
        "afkeur_registraties": [],
        "order_prio": list(prio_regels or []),
    })


def test_alleen_beheerder_ziet_prio_keuze():
    at = _open_venster(_db(), beheerder=False)
    assert not [p for p in at.get("button_group")]
    at = _open_venster(_db(), beheerder=True)
    assert any("Automatisch: Prio 2" in c.value for c in at.caption)


def test_beheerder_zet_prio_en_weer_terug_naar_automatisch():
    db = _db()
    at = _open_venster(db, beheerder=True)
    at.button_group(key="oa_prio").set_value("Prio 1").run()
    at.button(key="oa_prio_opslaan").click().run()
    assert not at.exception, at.exception
    assert db.tabellen["order_prio"][0]["productieordernr"] == "300"
    assert db.tabellen["order_prio"][0]["prio"] == 1

    at = _open_venster(db, beheerder=True)
    at.button_group(key="oa_prio").set_value("Automatisch").run()
    at.button(key="oa_prio_opslaan").click().run()
    assert not at.exception, at.exception
    assert db.tabellen["order_prio"] == []


# ---------- Planningspagina: pillen en kolommen ----------
def test_planning_pagina_toont_prio_en_overgeslagen_en_geen_gepland(monkeypatch):
    import st_aggrid
    import streamlit as st
    from streamlit.testing.v1 import AppTest

    from tests.nep_supabase import NepSupabase

    tabellen = []

    class _Antwoord:
        selected_rows = None

    def nep_aggrid(data, gridOptions=None, **_kw):
        tabellen.append((data.copy(), gridOptions))
        return _Antwoord()

    monkeypatch.setattr(st_aggrid, "AgGrid", nep_aggrid)
    st.cache_data.clear()

    def regel(nr, plaats, artikel, start):
        return {"productienummer": nr, "plaats": plaats, "artikel": artikel, "omschrijving": "As",
                "week": "2026-49", "uren": 2, "startVolgend": start, "startTheoretisch": start}

    week = [
        # Order 300: brootsen (BR001, groep E) komt vóór draaien, maar draaien is al gestart
        regel("300", "BR001", "P.ONDER", "01-12-2026"),
        regel("300", "DR004", "P.ONDER", "02-12-2026"),
        regel("301", "DR004", "P.BOVEN", "03-12-2026"),
    ]
    pagina = str(Path(__file__).resolve().parent.parent / "paginas" / "planning.py")
    at = AppTest.from_file(pagina, default_timeout=60)
    at.session_state["supabase"] = NepSupabase({
        "gegevens": [
            {"naam": "weekbezetting", "data": week, "bijgewerkt": "2026-12-01T00:00:00+00:00"},
            {"naam": "voorraad", "data": VOORRAAD, "bijgewerkt": "2026-12-01T00:00:00+00:00"},
        ],
        "order_starts": [{"id": 1, "productieordernr": "300", "bewerkingsplaats": "DR004",
                          "machine": "DR004", "operator": "Operator A",
                          "gestart_op": "2026-12-02T07:00:00+00:00",
                          "gestopt_op": "2026-12-02T09:00:00+00:00"}],
        "afkeur_registraties": [], "storingen": [],
    })
    at.session_state["is_beheerder"] = False
    at.run()
    assert not at.exception, at.exception
    rijen = [r for grid, _ in tabellen for r in grid.to_dict("records")]
    order300 = [r for r in rijen if r["productienr"] == "300"]
    order301 = [r for r in rijen if r["productienr"] == "301"]
    assert len(order300) == 2  # op elke bewerking van de order
    assert all(r["overgeslagen"] == "BR001" and r["prio"] == "Prio 2" for r in order300)
    assert order301[0]["overgeslagen"] == "" and order301[0]["prio"] == ""
    assert order301[0]["status"] == ""  # Gepland verborgen
    opties = tabellen[0][1]
    kolommen = [k["field"] for k in opties["columnDefs"] if not k.get("hide")]
    assert kolommen.index("overgeslagen") == kolommen.index("status") + 1
    st.cache_data.clear()
