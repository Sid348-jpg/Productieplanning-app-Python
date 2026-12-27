# Rooktest van de pagina Machinebenutting met verzonnen voorbeelddata (nep-database, nooit de echte).
from streamlit.testing.v1 import AppTest

from tests.nep_supabase import NepSupabase
from utils import planning_historie as ph


def _pagina():
    import streamlit as st
    from tests.nep_supabase import NepSupabase  # noqa: F401
    st.session_state.supabase = st.session_state.nep_db
    exec(open("paginas/benutting.py", encoding="utf-8").read(), {"__name__": "__main__"})


def _db(week):
    vorige = ph.week_plus(week, -1)
    volgende = ph.week_plus(week, 1)
    return NepSupabase({
        "gegevens": [
            {"naam": "geproduceerd", "bijgewerkt": "2026-12-01T10:00:00+00:00", "data": [
                {"bewerkingsplaats": "FR001", "jaarWeek": week, "uren": 20},
                {"bewerkingsplaats": "FR001", "jaarWeek": vorige, "uren": 30},
            ]},
            {"naam": "weekbezetting", "bijgewerkt": "2026-12-01T10:00:00+00:00", "data": [
                {"plaats": "FR001", "week": week, "uren": 5, "productienummer": "VB-1", "artikel": "VB"},
                {"plaats": "FR001", "week": volgende, "uren": 25, "productienummer": "VB-2", "artikel": "VB"},
            ]},
            {"naam": ph.NAAM, "bijgewerkt": "2026-12-01T10:00:00+00:00", "data": [
                {"week": vorige, "plaats": "FR001", "uren": 40},
                {"week": week, "plaats": "FR001", "uren": 30},
            ]},
        ],
        "order_starts": [], "afkeur_registraties": [], "stilstanden": [],
    })


def _start(week):
    at = AppTest.from_function(_pagina, default_timeout=30)
    at.session_state["nep_db"] = _db(week)
    return at.run()


def test_pagina_toont_drie_kengetallen_zonder_fout():
    week = ph.huidige_week()
    at = _start(week)
    assert not at.exception, at.exception
    tekst = " ".join(h.value for h in at.get("html"))
    for naam in ("Belading", "Benutting", "Planbetrouwbaarheid"):
        assert naam in tekst
    assert "bm3-meters" in tekst and "bm3-kp" in tekst
    # Huidige week: bewaarde planning 30 uur, gemaakt 20 uur -> planbetrouwbaarheid 67%
    assert "20 / 30 u" in tekst and "67%" in tekst


def test_afgelopen_week_vergelijkt_met_bewaarde_planning():
    week = ph.huidige_week()
    at = _start(week)
    at.selectbox[0].set_value(ph.week_plus(week, -1)).run()
    assert not at.exception, at.exception
    tekst = " ".join(h.value for h in at.get("html"))
    assert "30 / 40 u" in tekst  # geproduceerd / gepland van vorige week


def test_toekomstige_week_heeft_geen_planbetrouwbaarheid():
    week = ph.huidige_week()
    at = _start(week)
    at.selectbox[0].set_value(ph.week_plus(week, 1)).run()
    assert not at.exception, at.exception
    tekst = " ".join(h.value for h in at.get("html"))
    assert "niet te berekenen" in tekst


def test_achterstand_alleen_bij_de_huidige_week():
    week = ph.huidige_week()
    db = _db(week)
    db.tabellen["gegevens"][1]["data"].append(
        {"plaats": "FR001", "week": ph.week_plus(week, -3), "uren": 12, "productienummer": "VB-3", "artikel": "VB"})
    at = AppTest.from_function(_pagina, default_timeout=30)
    at.session_state["nep_db"] = db
    at.run()
    assert not at.exception, at.exception
    tekst = " ".join(h.value for h in at.get("html"))
    assert "Achterstand: 12 uur" in tekst and "Belading inclusief achterstand" in tekst and "Achterstand 12 u" in tekst
    at.selectbox[0].set_value(ph.week_plus(week, -1)).run()
    assert "Achterstand" not in " ".join(h.value for h in at.get("html"))


def test_gereed_gemeld_is_geen_achterstand():
    week = ph.huidige_week()
    oud = ph.week_plus(week, -3)
    db = _db(week)
    db.tabellen["gegevens"][1]["data"] += [
        {"plaats": "FR001", "week": oud, "uren": 10, "productienummer": "VB-A", "artikel": "VB-1"},
        {"plaats": "FR001", "week": oud, "uren": 5, "productienummer": "VB-B", "artikel": "VB-2"},
    ]
    db.tabellen["afkeur_registraties"] = [
        {"id": 1, "productieordernr": "VB-A", "bewerkingsplaats": "FR001", "gereed": True}]
    at = AppTest.from_function(_pagina, default_timeout=30)
    at.session_state["nep_db"] = db
    at.run()
    assert not at.exception, at.exception
    tekst = " ".join(h.value for h in at.get("html"))
    assert "Achterstand: 5 uur" in tekst and "(1 bewerkingen" in tekst
