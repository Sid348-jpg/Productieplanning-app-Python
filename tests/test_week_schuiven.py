# Tests: uren die niet in een week passen gaan naar een eerdere week (voorbeeldgegevens).
import datetime as dt
from pathlib import Path

import pandas as pd
import streamlit as st
from streamlit.testing.v1 import AppTest

from tests.nep_supabase import NepSupabase
from utils import planning_kaarten
from utils.status import GEPLAND, GEREED
from utils.week_schuiven import GRENS, achterstand_zonder_gereed, schuif_uren

NU = "2026-10"


def regel(order, week, uren, plaats="FR001", start="2026-04-01", status=GEPLAND):
    return {"plaats": plaats, "productienummer": order, "artikel": "A" + order,
            "week": week, "uren": float(uren), "app_status": status,
            "start_volgend": pd.Timestamp(start)}


def schuif(*regels, nu=NU):
    uit, info = schuif_uren(pd.DataFrame(list(regels)), nu)
    return uit.groupby(["productienummer", "week"])["uren"].sum().to_dict(), info


def test_welke_machines():
    assert GRENS["DR004"] == 60 and GRENS["DR0042"] == 120 and GRENS["DR0043"] == 120
    assert "DR003" not in GRENS and "DR001" not in GRENS


def test_eerste_startdatum_gaat_naar_voren():
    uren, info = schuif(regel("A", "2026-12", 50, start="2026-03-20"),
                        regel("B", "2026-12", 30, start="2026-03-27"))
    assert uren == {("B", "2026-12"): 30, ("A", "2026-12"): 30, ("A", "2026-11"): 20}
    assert info[("FR001", "A", "AA")] == {"naar_voren": {"2026-12": 20}, "te_laat": 0}


def test_volle_week_overslaan_en_eigen_orders_blijven():
    uren, _ = schuif(regel("A", "2026-13", 80), regel("B", "2026-12", 60))
    assert uren[("B", "2026-12")] == 60
    assert uren[("A", "2026-13")] == 60 and uren[("A", "2026-11")] == 20


def test_niet_haalbaar_komt_in_huidige_week():
    uren, info = schuif(regel("A", "2026-11", 150))
    assert uren == {("A", "2026-11"): 60, ("A", "2026-10"): 90}
    assert info[("FR001", "A", "AA")]["te_laat"] == 30


def test_twee_machines_order_max_60():
    uren, _ = schuif(regel("A", "2026-12", 80, plaats="DR0042"),
                     regel("B", "2026-12", 50, plaats="DR0042"))
    assert uren == {("A", "2026-12"): 60, ("A", "2026-11"): 20, ("B", "2026-12"): 50}


def test_achterstand_gereed_en_andere_machines_blijven():
    uren, info = schuif(regel("A", "2026-05", 90),
                        regel("B", "2026-12", 90, status=GEREED),
                        regel("C", "2026-12", 90, plaats="DR001"))
    assert uren == {("A", "2026-05"): 90, ("B", "2026-12"): 90, ("C", "2026-12"): 90}
    assert info == {}


def test_over_jaargrens():
    uren, _ = schuif(regel("A", "2027-01", 70), nu="2026-50")
    assert uren == {("A", "2027-01"): 60, ("A", "2026-53"): 10}


def test_planningpagina_toont_naar_voren_en_niet_haalbaar(monkeypatch):
    tegels = {}
    echte_tegel = planning_kaarten.order_tegel

    def nep_tegel(gegevens, weken, huidige):
        tegels[gegevens["productienr"]] = (gegevens, dict(weken), echte_tegel(gegevens, weken, huidige))
        return tegels[gegevens["productienr"]][2]

    monkeypatch.setattr(planning_kaarten, "order_tegel", nep_tegel)
    st.cache_data.clear()

    def week_code(over):
        jaar, week, _ = (dt.date.today() + dt.timedelta(weeks=over)).isocalendar()
        return f"{jaar}-{week:02d}"

    def rij(nr, plaats, uren):
        return {"productienummer": nr, "plaats": plaats, "artikel": "A" + nr, "omschrijving": "As",
                "week": week_code(1), "uren": uren, "startVolgend": "05-03-2027"}

    at = AppTest.from_file(str(Path(__file__).resolve().parent.parent / "paginas" / "planning.py"),
                           default_timeout=60)
    at.session_state["supabase"] = NepSupabase({
        "gegevens": [{"naam": "weekbezetting", "data": [rij("500", "FR001", 80), rij("501", "DR004", 150)],
                      "bijgewerkt": "2026-12-01T00:00:00+00:00"}],
        "order_starts": [], "afkeur_registraties": [], "storingen": [],
    })
    at.session_state["is_beheerder"] = False
    at.run()
    assert not at.exception, at.exception
    gegevens, weken, html = tegels["500"]
    assert list(weken.values())[:2] == [20, 60]
    assert "20,0 u naar voren uit Wk" in html and "Niet op tijd" not in html
    assert "Niet op tijd haalbaar: 30,0 u" in tegels["501"][2]


def test_gereed_is_geen_achterstand():
    uit = achterstand_zonder_gereed(pd.DataFrame([
        regel("A", "2026-08", 10, status=GEREED), regel("B", "2026-08", 5), regel("C", "2026-10", 7, status=GEREED),
    ]), NU)
    assert dict(zip(uit["productienummer"], uit["uren"])) == {"A": 0, "B": 5, "C": 7}


def _db_met_achterstand():
    deze_week = "{}-{:02d}".format(*dt.date.today().isocalendar()[:2])
    basis = {"plaats": "FR001", "omschrijving": "Voorbeeld", "startVolgend": "01-01-2026", "seriegrootte": 10}
    return NepSupabase({
        "gegevens": [{"naam": "weekbezetting", "bijgewerkt": "2026-01-01T10:00:00+00:00", "data": [
            {**basis, "productienummer": "VB-A", "artikel": "VB-1", "week": "2025-10", "uren": 10},
            {**basis, "productienummer": "VB-B", "artikel": "VB-2", "week": "2025-10", "uren": 5},
            {**basis, "productienummer": "VB-B", "artikel": "VB-2", "week": deze_week, "uren": 3},
        ]}],
        "afkeur_registraties": [
            {"id": 1, "productieordernr": "VB-A", "bewerkingsplaats": "FR001", "gereed": True}],
    })


def test_planning_en_tv_zonder_gereed_in_de_achterstand(monkeypatch):
    st.cache_data.clear()
    achterstand = {}
    echte_tegel = planning_kaarten.order_tegel

    def nep_tegel(gegevens, weken, huidige):
        achterstand[gegevens["productienr"]] = gegevens["achterstand"]
        return echte_tegel(gegevens, weken, huidige)

    monkeypatch.setattr(planning_kaarten, "order_tegel", nep_tegel)
    at = AppTest.from_file(str(Path(__file__).resolve().parent.parent / "paginas" / "planning.py"), default_timeout=60)
    at.session_state["supabase"] = _db_met_achterstand()
    at.run()
    assert not at.exception, at.exception
    tekst = " ".join(h.value for h in at.get("html"))
    # De gereed gemelde bewerking blijft zichtbaar, maar zonder achterstand
    assert achterstand == {"VB-A": 0, "VB-B": 5}
    assert "Achterstand 5,0 u" in tekst and "Achterstand 15,0 u" not in tekst  # capaciteitskaart

    def _tv():
        import streamlit as st
        from utils.tv_planning import planning_van_machine
        st.html(" ".join(r["tegel"] for r in planning_van_machine("FR001")))
    tv = AppTest.from_function(_tv, default_timeout=60)
    tv.session_state["supabase"] = _db_met_achterstand()
    tv.run()
    assert not tv.exception, tv.exception
    tekst = tv.get("html")[0].value
    assert "Achterstand 5,0 u" in tekst and "Achterstand 10,0 u" not in tekst and "VB-A" in tekst
    st.cache_data.clear()
