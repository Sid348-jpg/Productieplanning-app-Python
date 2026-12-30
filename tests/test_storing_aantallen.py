"""Machine in storing: lopende orders stoppen met verplicht aantal gemaakt (nep-database)."""
from pathlib import Path

from streamlit.testing.v1 import AppTest

from tests.nep_supabase import NepSupabase
from utils.status import ALLEEN_DEZE_KEER, TOTAAL_TOT_NU, toestand_per_machine

PAGINAS = Path(__file__).resolve().parent.parent / "paginas"
GEEN = (set(), set())


def _run(id_, order, plaats="FR002", **extra):
    return {"id": id_, "productieordernr": order, "artikelnummer": "VB-ART", "bewerkingsplaats": plaats,
            "machine": plaats, "operator": "Jan", "gestart_op": "2026-11-30T07:00:00+00:00",
            "gestopt_op": None, **extra}


def _pagina(naam, db, **sessie):
    at = AppTest.from_file(str(PAGINAS / naam), default_timeout=30)
    at.secrets["STORING_MELDERS"] = []
    at.session_state["supabase"] = db
    for sleutel, waarde in sessie.items():
        at.session_state[sleutel] = waarde
    return at.run()


def _klik(at, label):
    next(b for b in at.button if b.label == label).click()
    return at.run()


def _nieuwe_storing(db):
    at = _pagina("storingen.py", db, open_venster={"naam": "stilstand_melden", "gegevens": {}})
    at.selectbox(key="sm_plaats").set_value("FR002").run()
    at.selectbox(key="sm_oorzaak_Storing").set_value("Crash")
    at.text_area(key="sm_omschrijving").set_value("Voorbeeld")
    at.selectbox(key="sm_door").set_value("Siddiq Klein").run()
    assert not at.exception
    return at


def test_storing_vraagt_per_order_het_aantal_en_stopt_pas_daarna():
    db = NepSupabase({"storingen": [], "order_starts": [
        _run(1, "100", aantal_gemaakt=30, gestopt_op="2026-11-30T07:30:00+00:00"),
        _run(2, "100"), _run(3, "101"), _run(4, "102", "FR001")]})
    at = _nieuwe_storing(db)
    assert not [n for n in at.number_input if n.key == "sm_aantal_4"]  # andere machine: niet gevraagd

    _klik(at, "Melden")
    assert any("Order 100" in e.value for e in at.error)
    assert db.tabellen["storingen"] == [] and db.tabellen["order_starts"][1]["gestopt_op"] is None

    at.radio(key="sm_soort_2").set_value(TOTAAL_TOT_NU)
    at.number_input(key="sm_aantal_2").set_value(50)
    at.radio(key="sm_soort_3").set_value(ALLEEN_DEZE_KEER)
    at.number_input(key="sm_aantal_3").set_value(0)
    _klik(at, "Melden")
    assert not at.exception and len(db.tabellen["storingen"]) == 1
    runs = {r["id"]: r for r in db.tabellen["order_starts"]}
    assert runs[2]["gestopt_op"] and runs[2]["aantal_gemaakt"] == 20  # totaal 50, eerder 30
    assert runs[3]["gestopt_op"] and runs[3]["aantal_gemaakt"] == 0
    assert runs[4]["gestopt_op"] is None


def test_melding_draait_door_vraagt_niets():
    at = _nieuwe_storing(NepSupabase({"storingen": [], "order_starts": [_run(2, "100")]}))
    assert [n for n in at.number_input if n.key == "sm_aantal_2"]
    at.radio(key="sm_soort").set_value("Melding").run()
    assert not [n for n in at.number_input if n.key == "sm_aantal_2"]


def test_bijwerken_vraagt_het_aantal_van_een_order_die_nog_loopt():
    melding = {"id": 9, "soort": "Storing", "status": "Open", "bewerkingsplaats": "FR002", "machine": "FR002",
               "oorzaak": "Crash", "omschrijving": "Test", "start_tijd": "2026-11-30T06:00:00+00:00",
               "eind_tijd": None, "gemeld_door": "Jan", "fotos": []}
    db = NepSupabase({"storingen": [melding], "order_starts": [_run(2, "100")]})
    at = _pagina("storingen.py", db,
                 open_venster={"naam": "melding_bijwerken", "gegevens": {"melding": dict(melding)}})
    _klik(at, "Opslaan")
    assert any("Order 100" in e.value for e in at.error)
    at.radio(key="sb_soort_2").set_value(ALLEEN_DEZE_KEER)
    at.number_input(key="sb_aantal_2").set_value(12)
    _klik(at, "Opslaan")
    assert not at.exception
    run = db.tabellen["order_starts"][0]
    assert run["gestopt_op"] and (run["aantal_gemaakt"], run["gestopt_door_storing"]) == (12, "9")


def test_wekelijks_onderhoud_rood_vraagt_het_aantal():
    db = NepSupabase({"onderhoud_controles": [], "onderhoud_verantwoordelijken": [], "storingen": [],
                      "order_starts": [_run(2, "100")]})
    at = _pagina("onderhoud.py", db, open_venster={"naam": "onderhoud_afvinklijst", "gegevens": {"machine": "H50-2"}})
    at.number_input(key="wo_koel").set_value(6.5)
    at.number_input(key="wo_hydr").set_value(80)
    at.radio(key="wo_status").set_value("rood").run()
    at.text_area(key="wo_toelichting").set_value("Voorbeeld")
    at.text_input(key="wo_door").set_value("Piet")
    at.button(key="wo_opslaan").click().run()
    assert any("Order 100" in e.value for e in at.error) and db.tabellen["onderhoud_controles"] == []
    at.radio(key="wo_soort_2").set_value(ALLEEN_DEZE_KEER)
    at.number_input(key="wo_aantal_2").set_value(7)
    at.button(key="wo_opslaan").click().run()
    assert not at.exception
    run = db.tabellen["order_starts"][0]
    assert run["gestopt_op"] and run["aantal_gemaakt"] == 7


def test_verder_op_andere_machine_haalt_het_kaartje_weg():
    """Na de storing via de regel van de H50-2 gestart op de H50-1: het kaartje verhuist mee,
    en na gereedmelden staat de order nergens meer."""
    starts = [_run(1, "100", gestopt_op="2026-11-30T08:00:00+00:00"),
              _run(2, "100", machine="FR001", gestart_op="2026-11-30T09:00:00+00:00")]
    uit = toestand_per_machine({"FR001", "FR002"}, starts, set(), GEEN, GEEN)
    assert uit["FR002"]["orders"] == [] and len(uit["FR001"]["orders"]) == 1
    starts[1]["gestopt_op"] = "2026-11-30T10:00:00+00:00"
    uit = toestand_per_machine({"FR001", "FR002"}, starts, {("100", "FR002")}, GEEN, GEEN)
    assert uit["FR001"]["orders"] == [] and uit["FR002"]["orders"] == []
