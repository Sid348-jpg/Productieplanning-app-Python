# Het nieuwe Dashboard (paginas/startscherm.py, utils/startscherm.py).
# Geen database nodig.
from pathlib import Path

from streamlit.testing.v1 import AppTest

from components.machine_tekening import tekening
from utils.startscherm import GROEP_SOORT, groepen, machines_in_groep, soort_van

PAGINA = str(Path(__file__).resolve().parent.parent / "paginas" / "startscherm.py")


def test_groepen_zoals_in_de_planning():
    assert [keuze for _l, keuze, _n in groepen()] == [
        "A - Draaien", "B - Eisele - Emag", "C - Frezen", "D - Vertanden - Kasto - Boren", "E - Overige",
    ]
    assert set(GROEP_SOORT) == {letter for letter, *_ in groepen()}


def test_machines_per_groep_met_losse_sprints_en_stars():
    draaien = machines_in_groep("A")
    namen = [naam for _p, naam, _s in draaien]
    assert namen == ["Sprint 50", "Sprint 65-1", "Sprint 65-2", "Sprint 65-3",
                     "Star SR38-1", "Star SR38-2", "CTX400"]
    # Sprint 65-2 en 65-3 openen allebei de planning van DR0042
    assert [p for p, naam, _s in draaien if naam.startswith("Sprint 65-")] == ["DR004", "DR0042", "DR0042"]
    assert dict((naam, s) for _p, naam, s in draaien)["Star SR38-1"] == "langdraaien"


def test_tekening_per_machine():
    assert soort_van("WAS001") == "wassen"
    assert soort_van("BR001") == "brootsen"
    assert soort_van("AFPERS") == "afpersen"
    assert soort_van("BN001") == "boren"
    assert soort_van("ZG003") == "zagen"
    assert soort_van("FR006") == "frezen"
    assert soort_van("VT005") == "vertanden"
    # Elke machine van groep E heeft een tekening met lamp
    for _p, _n, soort in machines_in_groep("E"):
        assert soort in ("wassen", "brootsen", "afpersen", "boren")
        assert "#123456" in tekening(soort, "#123456")


def _knop(at, sleutel):
    return next(k for k in at.button if k.key == sleutel)


def test_van_hoofdscherm_via_groep_naar_machine():
    at = AppTest.from_file(PAGINA, default_timeout=30).run()
    assert not at.exception
    sleutels = {k.key for k in at.button}
    assert {"dk_starten", "dk_stoppen", "dk_voorraad", "dk_onderhoud", "dk_storing"} <= sleutels

    _knop(at, "dk_stoppen").click().run()
    assert "Order stoppen · kies de machinegroep" in at.subheader[0].value
    assert {"dk_g_A", "dk_g_E"} <= {k.key for k in at.button}

    _knop(at, "dk_g_C").click().run()
    assert "Frezen · kies de machine" in at.subheader[0].value
    assert len([k for k in at.button if (k.key or "").startswith("dk_m_")]) == len(machines_in_groep("C"))

    # Terug: eerst naar de groepen, dan naar het hoofdscherm
    _knop(at, "dash_terug").click().run()
    assert "kies de machinegroep" in at.subheader[0].value
    _knop(at, "dash_terug").click().run()
    assert "dk_starten" in {k.key for k in at.button}


def test_machine_kiezen_onthoudt_de_keuze_voor_de_planning():
    at = AppTest.from_file(PAGINA, default_timeout=30).run()
    _knop(at, "dk_starten").click().run()
    _knop(at, "dk_g_A").click().run()
    _knop(at, "dk_m_2").click().run()  # Sprint 65-2
    assert at.session_state["planning_keuze"] == {
        "groep": "A - Draaien", "plaats": "DR0042", "machine": "Sprint 65-2", "actie": "starten",
    }
    assert at.session_state["dash_actie"] is None


def test_planning_opent_gefilterd_op_de_gekozen_machine(monkeypatch):
    import st_aggrid

    from tests.nep_supabase import NepSupabase

    tabellen = []

    class _Antwoord:
        selected_rows = None

    def nep_aggrid(data, gridOptions=None, **_kw):
        tabellen.append(data.copy())
        return _Antwoord()

    monkeypatch.setattr(st_aggrid, "AgGrid", nep_aggrid)

    def regel(nr, plaats):
        return {"productienummer": nr, "plaats": plaats, "artikel": "P.VOORBEELD", "omschrijving": "As",
                "week": "2026-49", "uren": 2, "startVolgend": "01-12-2026", "startTheoretisch": "01-12-2026"}

    pagina = str(Path(__file__).resolve().parent.parent / "paginas" / "planning.py")
    at = AppTest.from_file(pagina, default_timeout=60)
    at.session_state["supabase"] = NepSupabase({
        "gegevens": [{"naam": "weekbezetting", "data": [regel("1", "DR004"), regel("2", "DR0042"),
                                                         regel("3", "FR003")],
                      "bijgewerkt": "2026-12-01T00:00:00+00:00"}],
        "order_starts": [], "afkeur_registraties": [], "storingen": [],
    })
    at.session_state["is_beheerder"] = False
    at.session_state["planning_keuze"] = {
        "groep": "A - Draaien", "plaats": "DR0042", "machine": "Sprint 65-2", "actie": "starten",
    }
    at.run()
    assert not at.exception, at.exception
    assert at.selectbox(key="planning_groep").value == "A - Draaien"
    assert at.selectbox(key="planning_machine").value == "DR0042"
    assert "Order starten op Sprint 65-2" in at.info[0].value
    assert [r for t in tabellen for r in t["productienr"]] == ["2"]

    # Andere groep kiezen: machinefilter terug naar alle machines
    tabellen.clear()
    at.selectbox(key="planning_groep").select("C - Frezen").run()
    assert not at.exception, at.exception
    assert at.selectbox(key="planning_machine").value == "Alle machines"
    assert [r for t in tabellen for r in t["productienr"]] == ["3"]
