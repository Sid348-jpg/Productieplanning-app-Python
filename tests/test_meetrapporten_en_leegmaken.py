# Meetrapport later bijvoegen en lijsten leegmaken (voorbeeldgegevens, nooit de echte database).
import datetime as dt
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from tests.nep_supabase import NepSupabase
from utils import leegmaken, meetrapporten
from utils.pce import lokale_tijd

PAGINAS = Path(__file__).resolve().parents[1] / "paginas"
TOT = dt.date(2026, 12, 10)


class _Bestand:
    name, type = "meét rapport.pdf", "application/pdf"

    def getvalue(self):
        return b"x"


def _start(nr, begin, eind, id_=1, **extra):
    return {"id": id_, "productieordernr": nr, "bewerkingsplaats": "DR004", "machine": "DR004",
            "artikelnummer": "ART", "operator": "Jan", "gestart_op": begin, "gestopt_op": eind, **extra}


def _reg(nr, op, id_=1, rapporten=(), gereed=True):
    return {"id": id_, "productieordernr": nr, "bewerkingsplaats": "DR004", "machine": "DR004",
            "artikelnummer": "ART", "operator": "Jan", "gereed": gereed, "insteltijd_min": 1,
            "cyclustijd_sec": 1, "meetrapporten": list(rapporten), "aangemaakt_op": op,
            "aantal_goed": 1, "totaal_afkeur": 0, "afkeur_regels": []}


def test_rapport_komt_achter_de_bestaande_rapporten():
    db = NepSupabase({"afkeur_registraties": [_reg("1/001", "2026-12-01", 7, [{"naam": "a", "pad": "a"}])]})
    meetrapporten.voeg_toe(db, 7, "1/001", [_Bestand()])
    lijst = db.tabellen["afkeur_registraties"][0]["meetrapporten"]
    assert [b["naam"] for b in lijst] == ["a", "meét rapport.pdf"]
    assert lijst[1]["pad"].startswith("1_001/") and lijst[1]["pad"].endswith("meet_rapport.pdf")


def test_zonder_sql_duidelijke_melding():
    db = NepSupabase({})

    def rpc(*_):
        fout = Exception("onbekend")
        fout.code = "PGRST202"
        raise fout
    db.rpc = rpc
    with pytest.raises(Exception, match="2027-01-meetrapport-bijvoegen.sql"):
        meetrapporten.voeg_toe(db, 7, "1", [_Bestand()])


def test_kies_orders_laat_open_lopende_en_nieuwe_orders_staan():
    oud, nieuw = "2026-12-01T10:00:00+00:00", "2026-12-20T10:00:00+00:00"
    starts = [_start("1/001", oud, oud, 1), _start("2", oud, oud, 2), _start("3", oud, None, 3),
              _start("4", oud, oud, 4), _start("9", oud, oud, 9)]
    regs = [_reg("1", oud, 1), _reg("4", nieuw, 4)]
    keuze = leegmaken.kies_orders({"1", "2", "3", "4"}, starts, regs, {"2/001"}, TOT, lokale_tijd)
    assert keuze["orders"] == ["1"]
    assert [s["id"] for s in keuze["starts"]] == [1] and [r["id"] for r in keuze["registraties"]] == [1]
    assert keuze["overgeslagen"] == 3


def test_kies_storingen_en_controles():
    oud = "2026-12-01T10:00:00+00:00"
    meldingen = [{"id": 1, "status": "Opgelost", "eind_tijd": oud}, {"id": 2, "status": "Open", "eind_tijd": None},
                 {"id": 3, "status": "Opgelost", "eind_tijd": oud},
                 {"id": 4, "status": "Opgelost", "eind_tijd": "2026-12-20T10:00:00+00:00"}]
    assert [m["id"] for m in leegmaken.kies_storingen(meldingen, TOT, lokale_tijd, [3])] == [1]
    controles = [{"id": 1, "machine": "A", "ingevuld_op": "2026-11-01"}, {"id": 2, "machine": "A", "ingevuld_op": oud},
                 {"id": 3, "machine": "B", "ingevuld_op": "2026-11-01"}]
    assert [c["id"] for c in leegmaken.kies_controles(controles, TOT, lokale_tijd)] == [1]


def _pagina(naam, tabellen, beheerder=True):
    import streamlit as st
    st.cache_data.clear()
    at = AppTest.from_file(str(PAGINAS / naam), default_timeout=60)
    at.session_state["supabase"] = NepSupabase(tabellen)
    at.session_state["is_beheerder"] = beheerder
    at.secrets["BEHEERDER_EMAIL"] = "test@example.invalid"
    at.session_state["gebruiker"] = "test@example.invalid"
    return at


def _leeg(at, sleutel):
    at.toggle(key=f"lm_{sleutel}_open").set_value(True).run()
    assert not at.exception, at.exception
    at.date_input(key=f"lm_{sleutel}_tot").set_value(TOT).run()
    assert at.button(key=f"lm_{sleutel}_knop").disabled
    next(c for c in at.checkbox if str(c.key).startswith(f"lm_{sleutel}_zeker")).check().run()
    at.button(key=f"lm_{sleutel}_knop").click().run()
    assert not at.exception, at.exception
    assert any("Leeggemaakt" in s.value for s in at.success)


def _controle_tabellen(orders=True):
    oud = "2026-12-01T10:00:00+00:00"
    gegevens = [{"naam": "orders", "data": [{"ordernummer": "2/001"}], "bijgewerkt": oud},
                {"naam": "weekbezetting", "data": [{"productienummer": "2/001"}], "bijgewerkt": oud}]
    return {"gegevens": gegevens if orders else [],
            "order_starts": [_start("1", oud, oud, 1), _start("2", oud, oud, 2)],
            "afkeur_registraties": [_reg("1", oud, 1), _reg("2", oud, 2)], "orderhistorie": [], "vrije_dagen": []}


def test_controle_tab_leegmaken():
    at = _pagina("beheer.py", _controle_tabellen()).run()
    assert not at.exception, at.exception
    _leeg(at, "controle")
    db = at.session_state["supabase"]
    assert [r["id"] for r in db.tabellen["afkeur_registraties"]] == [2]
    assert [r["id"] for r in db.tabellen["order_starts"]] == [2]


def test_controle_tab_verwijdert_niets_zonder_orderlijst():
    at = _pagina("beheer.py", _controle_tabellen(orders=False)).run()
    at.toggle(key="lm_controle_open").set_value(True).run()
    assert any("niets verwijderd" in e.value for e in at.error)


def test_controle_tab_rapport_bijvoegen_toont_uploadveld():
    at = _pagina("beheer.py", _controle_tabellen()).run()
    at.toggle(key="controle_bijvoegen").set_value(True).run()
    at.selectbox(key="controle_rapport_0").select_index(0).run()
    assert not at.exception, at.exception
    assert at.button(key="mr_opslaan_controle").disabled


def test_storingen_en_onderhoud_leegmaken():
    oud = "2026-12-01T10:00:00+00:00"
    at = _pagina("storingen.py", {"storingen": [
        {"id": 1, "bewerkingsplaats": "DR004", "machine": "DR004", "soort": "Storing", "status": "Opgelost",
         "start_tijd": oud, "eind_tijd": "2026-12-02T10:00:00+00:00", "fotos": []}]}).run()
    assert not at.exception, at.exception
    _leeg(at, "storingen")
    assert at.session_state["supabase"].tabellen["storingen"] == []

    controle = {"machine": "DR004", "bewerkingsplaats": "DR004", "status": "groen", "week": "2026-W48", "fotos": []}
    at = _pagina("onderhoud.py", {"onderhoud_controles": [
        {**controle, "id": 1, "ingevuld_op": "2026-11-20T10:00:00+00:00"},
        {**controle, "id": 2, "ingevuld_op": oud}]}).run()
    assert not at.exception, at.exception
    _leeg(at, "onderhoud")
    assert [c["id"] for c in at.session_state["supabase"].tabellen["onderhoud_controles"]] == [2]


def test_alleen_de_beheerder_ziet_leegmaken():
    at = _pagina("storingen.py", {"storingen": []}, beheerder=False).run()
    assert not at.exception and not [t for t in at.toggle if str(t.key).startswith("lm_")]


def test_afkeurpagina_venster_om_rapport_bij_te_voegen():
    at = _pagina("afkeur.py", {"afkeur_registraties": [_reg("1", "2026-12-01T10:00:00+00:00", 5)],
                               "afkeur_historie": [], "gegevens": []}, beheerder=False).run()
    at.button(key="ks_knop_afk_0_0").click().run()
    assert not at.exception, at.exception
    assert at.button(key="mr_opslaan_afkeur").disabled
    at.run()  # pagina laadt opnieuw (bestand kiezen op een telefoon): venster blijft open
    assert at.button(key="mr_opslaan_afkeur")


def _order_venster():
    from components.order_actie import order_actie
    order_actie("1", "ART", "DR004", gereed=True)


def test_operator_kan_rapport_bijvoegen_bij_gereedgemelde_order():
    import streamlit as st
    st.cache_data.clear()
    at = AppTest.from_function(_order_venster, default_timeout=60)
    at.session_state["supabase"] = NepSupabase(
        {"afkeur_registraties": [_reg("1", "2026-12-01T10:00:00+00:00", 5)], "order_starts": [], "gegevens": []})
    at.run()
    assert not at.exception, at.exception
    assert at.button(key="mr_opslaan_planning").disabled


def test_controle_telt_rapport_bij_andere_registratie_van_dezelfde_bewerking(monkeypatch):
    from utils import controle
    oud = "2026-12-01T10:00:00+00:00"
    regs = [_reg("1", oud, 1), _reg("1", oud, 2, [{"pad": "x"}], gereed=False), _reg("2", oud, 3)]
    monkeypatch.setattr(controle, "haal_starts", lambda: [])
    monkeypatch.setattr(controle, "haal_alles", lambda *a, **k: regs)
    monkeypatch.setattr(controle, "overgeslagen_bevindingen", lambda *a: [])
    assert [b["nr"] for b in controle.bereken_bevindingen() if b["type"] == "rapport"] == ["2"]
