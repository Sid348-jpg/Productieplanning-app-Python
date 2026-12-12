# Tests voor de prio per machine (utils/prio.py), de rode pil bij overgeslagen stappen en
# de pillen in de planning. Verzonnen voorbeeldartikelen en -orders, geen echte database.
from pathlib import Path

import pandas as pd

from utils.overgeslagen import overgeslagen_per_order
from utils.prio import (
    bewaar_prio,
    handmatige_prio,
    nieuwe_top,
    prio_per_bewerking,
    rijen_per_machine,
    urgentie,
    urgentie_artikel,
)
from utils.status import GEPLAND, GEREED, IN_PRODUCTIE, _huidige_week_code

VOORRAAD = [
    {"artikelnummer": "P.LEEG", "voorraad": 0, "minimum": 10},
    {"artikelnummer": "P.ONDER", "voorraad": 4, "minimum": 10},
    {"artikelnummer": "P.OP", "voorraad": 10, "minimum": 10},
    {"artikelnummer": "P.BOVEN", "voorraad": 11, "minimum": 10},
    {"artikelnummer": "P.GEENMIN", "voorraad": 0, "minimum": 0},
]


def test_urgentie_op_voorraad_tegenover_minimum():
    assert urgentie(0, 10) == 1
    assert urgentie(-3, 10) == 1
    assert urgentie(4, 10) == 2
    assert urgentie(10, 10) == 3
    assert urgentie(11, 10) is None
    assert urgentie(0, 0) is None  # zonder minimumvoorraad niet urgent
    assert urgentie(None, 10) is None
    assert urgentie_artikel("P.ONDER", VOORRAAD) == 2
    assert urgentie_artikel("P.ONBEKEND", VOORRAAD) is None


def _planning(regels):
    return pd.DataFrame(
        regels, columns=["productienummer", "plaats", "artikel", "app_status", "startVolgend"]
    )


# Machine DR004: vijf urgente bewerkingen en één niet urgente
DR004 = [
    ("100", "DR004", "P.OP", GEPLAND, "01-12-2026"),       # urgentie 3
    ("101", "DR004", "P.ONDER", GEPLAND, "05-12-2026"),    # urgentie 2, later
    ("102", "DR004", "P.ONDER", IN_PRODUCTIE, "02-12-2026"),  # urgentie 2, eerder
    ("103", "DR004", "P.LEEG", GEPLAND, "09-12-2026"),     # urgentie 1
    ("104", "DR004", "P.BOVEN", GEPLAND, "01-12-2026"),    # niet urgent
    ("105", "DR004", "P.GEENMIN", GEPLAND, "01-12-2026"),  # geen minimum
    ("106", "FR003", "P.LEEG", GEPLAND, "03-12-2026"),     # andere machine
]


def _prio(planning, handmatig=None):
    rijen = rijen_per_machine(_planning(planning), VOORRAAD, handmatig or {}, huidige_week="2026-50")
    return rijen, prio_per_bewerking(rijen)


def test_per_machine_drie_plekken_meest_urgent_eerst():
    rijen, prio = _prio(DR004)
    assert rijen["DR004"] == [("103", "DR004"), ("102", "DR004"), ("101", "DR004"), ("100", "DR004")]
    assert prio == {("103", "DR004"): 1, ("102", "DR004"): 2, ("101", "DR004"): 3,
                    ("106", "FR003"): 1}


def test_prio_1_gereed_dan_schuift_alles_op():
    planning = [r if r[0] != "103" else ("103", "DR004", "P.LEEG", GEREED, "09-12-2026") for r in DR004]
    _, prio = _prio(planning)
    assert prio[("102", "DR004")] == 1
    assert prio[("101", "DR004")] == 2
    assert prio[("100", "DR004")] == 3  # de eerstvolgende in de rij
    assert ("103", "DR004") not in prio


def test_vastgezette_plekken_gaan_voor_en_schuiven_ook_op():
    # Siddiq heeft 104 (niet urgent) op 1 gezet; de rest van de top 3 is mee bewaard
    handmatig = handmatige_prio([
        {"productieordernr": "104", "bewerkingsplaats": "DR004", "prio": 1},
        {"productieordernr": "103", "bewerkingsplaats": "DR004", "prio": 2},
        {"productieordernr": "102", "bewerkingsplaats": "DR004", "prio": 3},
        {"productieordernr": "100", "bewerkingsplaats": "DR004", "prio": 0},  # geen prio
        {"productieordernr": "999", "bewerkingsplaats": "", "prio": 1},       # oude regel
    ])
    _, prio = _prio(DR004, handmatig)
    assert [k for k, v in sorted(prio.items(), key=lambda x: x[1]) if k[1] == "DR004"] == [
        ("104", "DR004"), ("103", "DR004"), ("102", "DR004")]
    # 104 gereed: 103 -> 1, 102 -> 2, eerstvolgende automatisch (101) -> 3; 100 blijft eruit
    planning = [r if r[0] != "104" else ("104", "DR004", "P.BOVEN", GEREED, "01-12-2026") for r in DR004]
    _, prio = _prio(planning, handmatig)
    assert prio[("103", "DR004")] == 1 and prio[("102", "DR004")] == 2
    assert prio[("101", "DR004")] == 3 and ("100", "DR004") not in prio


def test_nieuwe_top_en_bewaren():
    from tests.nep_supabase import NepSupabase

    rij = [("103", "DR004"), ("102", "DR004"), ("101", "DR004"), ("100", "DR004")]
    assert nieuwe_top(rij, ("100", "DR004"), 1) == [("100", "DR004"), ("103", "DR004"), ("102", "DR004")]
    assert nieuwe_top(rij, ("103", "DR004"), 3) == [("102", "DR004"), ("101", "DR004"), ("103", "DR004")]

    db = NepSupabase({"order_prio": [
        {"productieordernr": "101", "bewerkingsplaats": "DR004", "prio": 3},
    ]})
    bewaar_prio(db, "100", "DR004", 1, rij, {("101", "DR004"): 3})
    bewaard = {(r["productieordernr"], r["prio"]) for r in db.tabellen["order_prio"]}
    assert bewaard == {("100", 1), ("103", 2), ("102", 3)}  # 101 is weer automatisch
    bewaar_prio(db, "100", "DR004", None, rij, {})
    assert ("100", 1) not in {(r["productieordernr"], r["prio"]) for r in db.tabellen["order_prio"]}
    bewaar_prio(db, "103", "DR004", 0, rij, {})
    assert ("103", 0) in {(r["productieordernr"], r["prio"]) for r in db.tabellen["order_prio"]}


def test_overgeslagen_per_order():
    bevindingen = [
        {"nr": "900002", "plaats": "BR001"},
        {"nr": "900002/001", "plaats": "WAS002"},
        {"nr": "900002", "plaats": "BR001"},
    ]
    assert overgeslagen_per_order(bevindingen) == {"900002": ["BR001", "WAS002"]}


def test_pil_renderer_zet_kleuren_en_haalt_bolletje_weg():
    from utils.tabel_stijl import PIL_PRIO, PIL_STATUS, pil_renderer

    js = pil_renderer(PIL_STATUS, twee_regels=True).js_code
    assert "🟣 Gepland" in js and "textContent" in js and "innerHTML" not in js
    assert "var tweeRegels = true" in js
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

    week = [
        {"productienummer": "300", "plaats": "DR004", "artikel": "P.ONDER",
         "startVolgend": "05-03-2026", "startTheoretisch": "05-03-2026"},
        {"productienummer": "301", "plaats": "DR004", "artikel": "P.LEEG",
         "startVolgend": "02-03-2026", "startTheoretisch": "02-03-2026"},
    ]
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
    assert any("Nu: Prio 2" in c.value for c in at.caption)


def test_beheerder_zet_bewerking_op_prio_1_en_weer_automatisch():
    db = _db()
    at = _open_venster(db, beheerder=True)
    at.button_group(key="oa_prio").set_value("Prio 1").run()
    at.button(key="oa_prio_opslaan").click().run()
    assert not at.exception, at.exception
    bewaard = {(r["productieordernr"], r["bewerkingsplaats"], r["prio"]) for r in db.tabellen["order_prio"]}
    assert bewaard == {("300", "DR004", 1), ("301", "DR004", 2)}

    at = _open_venster(db, beheerder=True)
    assert any("Nu: Prio 1" in c.value for c in at.caption)
    at.button_group(key="oa_prio").set_value("Automatisch").run()
    at.button(key="oa_prio_opslaan").click().run()
    assert not at.exception, at.exception
    assert [r["productieordernr"] for r in db.tabellen["order_prio"]] == ["301"]


# ---------- Planningspagina: pillen en kolommen ----------
def test_planning_pagina_toont_prio_en_overgeslagen_en_geen_gepland(monkeypatch):
    import streamlit as st
    from streamlit.testing.v1 import AppTest

    from tests.nep_supabase import NepSupabase
    from utils import planning_kaarten

    tegels = []  # (gegevens van de tegel, html)
    echte_tegel = planning_kaarten.order_tegel

    def nep_tegel(regel, weken, huidige):
        html = echte_tegel(regel, weken, huidige)
        tegels.append((regel, html))
        return html

    monkeypatch.setattr(planning_kaarten, "order_tegel", nep_tegel)
    st.cache_data.clear()

    def regel(nr, plaats, artikel, start):
        return {"productienummer": nr, "plaats": plaats, "artikel": artikel, "omschrijving": "As",
                "week": _huidige_week_code(), "uren": 2, "startVolgend": start,
                "startTheoretisch": start}

    week = [
        # Order 300: brootsen (BR001, groep E) komt vóór draaien, maar draaien is al gestart
        regel("300", "BR001", "P.ONDER", "01-12-2026"),
        regel("300", "DR004", "P.ONDER", "02-12-2026"),
        regel("301", "DR004", "P.BOVEN", "03-12-2026"),
        dict(regel("302", "FR003", "P.BOVEN", "03-01-2020"), week="2020-01"),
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
    order300 = [(r, h) for r, h in tegels if r["productienr"] == "300"]
    order301 = [r for r, _ in tegels if r["productienr"] == "301"]
    assert len(order300) == 2  # op elke bewerking van de order
    # elke bewerking staat als enige urgente op zijn eigen machine: Prio 1
    assert all(r["overgeslagen"] == ["BR001"] and r["prio"] == "Prio 1" for r, _ in order300)
    assert all("⚠ BR001" in h for _, h in order300)  # rode pil met de overgeslagen stap
    assert order301[0]["overgeslagen"] == [] and order301[0]["prio"] == ""
    assert order301[0]["status"] == ""  # Gepland verborgen
    oud = [(r, h) for r, h in tegels if r["productienr"] == "302"][0]
    assert oud[0]["achterstand"] > 0  # uren in een week die al voorbij is: rood blokje
    assert "Achterstand" in oud[1]
    # elke tegel is aan te tikken (knop over de tegel)
    assert len([b for b in at.button if b.key.startswith("ks_knop_")]) == 4
    st.cache_data.clear()


def test_te_late_bewerkingen_gaan_altijd_voor_op_voorraad():
    # 104 (voorraad ruim boven minimum) en 105 (geen minimum) zijn te laat: week voor 2026-50
    planning = _planning(DR004)
    planning["week"] = "2026-50"
    planning["uren"] = 2
    planning.loc[planning["productienummer"] == "104", "week"] = "2026-48"
    planning.loc[planning["productienummer"] == "105", "week"] = "2026-47"
    planning.loc[planning["productienummer"] == "105", "startVolgend"] = "01-11-2026"
    rijen = rijen_per_machine(planning, VOORRAAD, {}, huidige_week="2026-50")
    # eerst de te late (vroegste start eerst), daarna de voorraadrij
    assert rijen["DR004"][:3] == [("105", "DR004"), ("104", "DR004"), ("103", "DR004")]
    assert len(rijen["DR004"]) == 6
    # een te late bewerking zonder uren telt niet als te laat
    planning["uren"] = 0
    assert ("104", "DR004") not in rijen_per_machine(planning, VOORRAAD, {}, huidige_week="2026-50")["DR004"]
