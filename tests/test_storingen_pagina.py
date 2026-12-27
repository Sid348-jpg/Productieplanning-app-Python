# Rooktest voor de pagina Storingen (paginas/storingen.py): hervatten na een storing.
# Werkt met een nep-database (tests/nep_supabase.py), nooit met de echte Supabase.
from pathlib import Path

from streamlit.testing.v1 import AppTest

from tests.nep_supabase import NepSupabase

PAGINA = str(Path(__file__).resolve().parent.parent / "paginas" / "storingen.py")


def _gestopte_run(id_, order, plaats):
    return {
        "id": id_, "productieordernr": order, "artikelnummer": f"ART{order}",
        "bewerkingsplaats": plaats, "machine": plaats, "machinegroep": "Draaien",
        "operator": "Jan", "gestart_op": "2026-11-30T07:00:00+00:00",
        "gestopt_op": "2026-11-30T08:00:00+00:00", "gestopt_door_storing": "7",
    }


VRAAG = {
    "soort": "Storing", "machine_tekst": "DR004 - Test", "reden": "opgelost",
    "eind": "2026-11-30T09:00:00+01:00",
    "runs": [_gestopte_run(1, "100", "DR004"), _gestopte_run(2, "101", "DR004")],
}


def _run(at):
    """In de browser blijft het venster open bij een klik erin; AppTest draait
    steeds de hele pagina, dus de vraag telkens opnieuw klaarzetten."""
    at.session_state["hervat_vraag"] = VRAAG
    return at.run()


def _start(db):
    at = AppTest.from_file(PAGINA, default_timeout=30)
    at.secrets["STORING_MELDERS"] = []
    at.session_state["supabase"] = db
    return _run(at)


def test_hervatten_en_verplaatsen():
    db = NepSupabase({"storingen": [], "order_starts": [], "order_verplaatsingen": []})
    at = _start(db)
    assert not at.exception
    # Order 100: zelfde machine; order 101: verplaatst naar DR005
    at.radio(key="hv_keuze_2").set_value("verplaatst"); _run(at)
    at.selectbox(key="hv_naar_2").set_value("DR005"); _run(at)
    at.button(key="hv_opslaan").click(); _run(at)  # Opslaan
    assert not at.exception

    nieuw = {r["productieordernr"]: r for r in db.tabellen["order_starts"]}
    assert nieuw["100"]["machine"] == "DR004" and nieuw["100"]["bewerkingsplaats"] == "DR004"
    assert nieuw["101"]["machine"] == "DR005" and nieuw["101"]["bewerkingsplaats"] == "DR005"
    assert nieuw["100"]["operator"] == "Jan"
    assert db.tabellen["order_verplaatsingen"] == [
        {"productieordernr": "101", "van_plaats": "DR004", "naar_plaats": "DR005",
         "storing_id": "7", "id": nieuw["101"]["id"] + 1}
    ]


def test_niet_hervatten_doet_niets():
    db = NepSupabase({"storingen": [], "order_starts": [], "order_verplaatsingen": []})
    at = _start(db)
    at.radio(key="hv_keuze_1").set_value("niet"); _run(at)
    at.radio(key="hv_keuze_2").set_value("niet"); _run(at)
    at.button(key="hv_opslaan").click(); _run(at)
    assert not at.exception
    assert db.tabellen["order_starts"] == []


def test_bezette_machine_geeft_melding():
    bezet = {"id": 50, "productieordernr": "999", "bewerkingsplaats": "DR004",
             "machine": "DR004", "gestart_op": "2026-11-30T10:00:00+00:00", "gestopt_op": None}
    db = NepSupabase({"storingen": [], "order_starts": [bezet], "order_verplaatsingen": []})
    at = _start(db)
    at.radio(key="hv_keuze_2").set_value("niet"); _run(at)
    at.button(key="hv_opslaan").click(); _run(at)
    assert not at.exception
    assert len(db.tabellen["order_starts"]) == 1
    assert any("loopt al een order" in w.value for w in at.warning)


def test_verplaatsen_naar_losse_machine_van_dr0042():
    db = NepSupabase({"storingen": [], "order_starts": [], "order_verplaatsingen": []})
    at = _start(db)
    at.radio(key="hv_keuze_1").set_value("niet"); _run(at)
    at.radio(key="hv_keuze_2").set_value("verplaatst"); _run(at)
    at.selectbox(key="hv_naar_2").set_value("Sprint 65-3"); _run(at)
    at.button(key="hv_opslaan").click(); _run(at)
    assert not at.exception
    nieuw = db.tabellen["order_starts"][0]
    assert nieuw["machine"] == "Sprint 65-3" and nieuw["bewerkingsplaats"] == "DR0042"
    assert db.tabellen["order_verplaatsingen"][0]["naar_plaats"] == "DR0042"


def test_monteursinzet_geregeld_zet_status_in_behandeling():
    melding = {
        "id": 9, "soort": "Storing", "status": "Open", "bewerkingsplaats": "DR004",
        "machine": None, "oorzaak": "Crash", "omschrijving": "Test",
        "start_tijd": "2026-11-30T07:00:00+00:00", "eind_tijd": None,
        "gemeld_door": "Jan", "fotos": [],
    }
    db = NepSupabase({"storingen": [melding], "order_starts": [], "order_verplaatsingen": []})
    at = AppTest.from_file(PAGINA, default_timeout=30)
    at.secrets["STORING_MELDERS"] = []
    at.session_state["supabase"] = db
    at.run()
    at.checkbox(key="monteur_9").check().run()
    assert not at.exception
    assert db.tabellen["storingen"][0]["status"] == "In behandeling"
    # Bij In behandeling staat het vakje er niet meer
    assert not [c for c in at.checkbox if c.key == "monteur_9"]


def test_opgelost_zet_vinkje_voor_eindtijd_vanzelf_aan():
    melding = {
        "id": 9, "soort": "Storing", "status": "Open", "bewerkingsplaats": "DR004",
        "machine": None, "oorzaak": "Crash", "omschrijving": "Test",
        "start_tijd": "2026-11-30T07:00:00+00:00", "eind_tijd": None,
        "gemeld_door": "Jan", "fotos": [],
    }
    db = NepSupabase({"storingen": [melding], "order_starts": [], "order_verplaatsingen": []})
    at = AppTest.from_file(PAGINA, default_timeout=30)
    at.secrets["STORING_MELDERS"] = []
    at.session_state["supabase"] = db
    at.session_state["open_venster"] = {
        "naam": "melding_bijwerken", "gegevens": {"melding": dict(melding)}
    }
    at.run()

    def vinkje():
        return next(c for c in at.checkbox if (c.key or "").startswith("sb_heeft_eind"))

    assert not at.exception and vinkje().value is False
    at.selectbox(key="sb_status").set_value("Opgelost").run()
    assert not at.exception and vinkje().value is True
    assert at.date_input(key="sb_eind_datum").value and at.time_input(key="sb_eind_tijd").value
    # Toch niet opgelost: het vinkje gaat weer uit; daarna Opgelost: weer aan
    at.selectbox(key="sb_status").set_value("In behandeling").run()
    assert vinkje().value is False
    at.selectbox(key="sb_status").set_value("Opgelost").run()
    assert vinkje().value is True
    next(b for b in at.button if b.label == "Opslaan").click().run()
    assert not at.exception
    assert db.tabellen["storingen"][0]["status"] == "Opgelost"
    assert db.tabellen["storingen"][0]["eind_tijd"]


def test_nieuwe_melding_opgelost_zet_vinkje_voor_eindtijd_vanzelf_aan():
    db = NepSupabase({"storingen": [], "order_starts": [], "order_verplaatsingen": []})
    at = AppTest.from_file(PAGINA, default_timeout=30)
    at.secrets["STORING_MELDERS"] = []
    at.session_state["supabase"] = db
    at.session_state["open_venster"] = {"naam": "stilstand_melden", "gegevens": {}}
    at.run()

    def vinkje():
        return next(c for c in at.checkbox if (c.key or "").startswith("sm_eind_bekend"))

    assert not at.exception and vinkje().value is False
    at.selectbox(key="sm_status").set_value("Opgelost").run()
    assert not at.exception and vinkje().value is True
    assert at.date_input(key="sm_eind_datum").value and at.time_input(key="sm_eind_tijd").value
    at.selectbox(key="sm_status").set_value("Open").run()
    assert vinkje().value is False
    # Zelf aanzetten (gepland onderhoud) blijft staan bij In behandeling
    vinkje().check().run()
    at.selectbox(key="sm_status").set_value("In behandeling").run()
    assert not at.exception and vinkje().value is True
