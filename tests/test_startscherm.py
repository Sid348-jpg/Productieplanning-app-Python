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


def test_alle_stappen_staan_in_een_keer_in_de_pagina():
    # Snel: wisselen tussen stappen gebeurt in de browser (CSS :target), niet op de server
    at = AppTest.from_file(PAGINA, default_timeout=30)
    at.session_state["mag_stoppen"] = True
    at.run()
    assert not at.exception
    sleutels = {k.key for k in at.button}
    for actie in ("starten", "stoppen"):
        for letter, *_ in groepen():
            aantal = len([s for s in sleutels if s.startswith(f"dk_m_{actie}_{letter}_")])
            assert aantal == len(machines_in_groep(letter)), (actie, letter)
    tekst = " ".join(h.proto.body for h in at.get("html"))
    for href in ("#dg-starten", "#dg-stoppen", "#dg-starten-A", "#dg-stoppen-E"):
        assert f"href='{href}'" in tekst, href
    # Elk anker waar een kaart of Terug-knop naartoe wijst, bestaat ook
    assert "id='dg-starten-C'" in tekst and "id='dg-stoppen'" in tekst
    assert "scherm_dg_starten_A" in tekst  # regel die de stap alleen bij :target toont
    # Voorraad, Onderhoud en Storing: gewone links die het menu van Streamlit aanklikken
    for pagina in ("voorraad", "onderhoud", "storingen"):
        assert f"href='/{pagina}' data-dg-menu='{pagina}'" in tekst, pagina


def test_wassen_tekent_een_vaatwasser_geen_magnetron():
    svg = tekening("wassen", "#123456")
    assert "#123456" in svg  # lamp
    assert svg.count("<circle") >= 4  # borden in het rek (plus de knoppen van het paneel)


def test_machine_kiezen_onthoudt_de_keuze_voor_de_planning():
    at = AppTest.from_file(PAGINA, default_timeout=30)
    at.session_state["mag_stoppen"] = True
    at.run()
    _knop(at, "dk_m_starten_A_2").click().run()  # Sprint 65-2
    assert at.session_state["planning_keuze"] == {
        "groep": "A - Draaien", "plaats": "DR0042", "machine": "Sprint 65-2", "actie": "starten",
    }


def test_machine_kiezen_bij_stoppen():
    at = AppTest.from_file(PAGINA, default_timeout=30)
    at.session_state["mag_stoppen"] = True
    at.run()
    _knop(at, "dk_m_stoppen_E_0").click().run()
    assert at.session_state["planning_keuze"]["actie"] == "stoppen"
    assert at.session_state["planning_keuze"]["groep"] == "E - Overige"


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


def test_tegel_gereedschap_boeken_heeft_dezelfde_stappen_als_order_starten():
    at = AppTest.from_file(PAGINA, default_timeout=30)
    at.session_state["mag_stoppen"] = True
    at.run()
    assert not at.exception
    sleutels = {k.key for k in at.button}
    for letter, *_ in groepen():
        aantal = len([s for s in sleutels if s.startswith(f"dk_m_gereedschap_{letter}_")])
        assert aantal == len(machines_in_groep(letter)), letter
    tekst = " ".join(h.proto.body for h in at.get("html"))
    assert "Gereedschap boeken" in tekst
    assert "href='#dg-gereedschap'" in tekst and "href='#dg-gereedschap-A'" in tekst
    assert "id='dg-gereedschap-C'" in tekst


def test_machine_kiezen_bij_gereedschap_boeken_zet_de_voorkeur():
    at = AppTest.from_file(PAGINA, default_timeout=30)
    at.session_state["mag_stoppen"] = True
    at.run()
    _knop(at, "dk_m_gereedschap_A_2").click().run()  # Sprint 65-2 (switch_page kent hier geen menu)
    assert at.session_state["gb_start"] == {"plaats": "DR0042", "machine": "Sprint 65-2"}
    assert "planning_keuze" not in at.session_state  # niet naar de planning


def test_zonder_recht_geen_order_stoppen():
    at = AppTest.from_file(PAGINA, default_timeout=30)
    at.session_state["mag_stoppen"] = False
    at.run()
    assert not at.exception
    sleutels = {k.key for k in at.button}
    assert not [s for s in sleutels if s.startswith("dk_m_stoppen_")]
    assert [s for s in sleutels if s.startswith("dk_m_starten_")]
    tekst = " ".join(h.proto.body for h in at.get("html"))
    assert "id='dg-stoppen" not in tekst and "id='dg-starten'" in tekst
