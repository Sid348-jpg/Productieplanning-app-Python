# Tests voor het tabblad Parameters op de pagina Beheer
# (components/beheer_parameters.py). Nep-database, nooit de echte Supabase.
from streamlit.testing.v1 import AppTest

from tests.nep_supabase import NepSupabase


def _db():
    return NepSupabase({
        "gereedschap_parameters": [
            {"id": 1, "bewerking": "Draaien", "naam": "Koelmiddeldruk", "eenheid": "bar", "volgorde": 1},
            {"id": 2, "bewerking": "Draaien", "naam": "Spaanbreker", "eenheid": None, "volgorde": 2},
            {"id": 3, "bewerking": "Frezen", "naam": "Koelmiddeldruk", "eenheid": "bar", "volgorde": 1},
        ],
        "gereedschap_testen": [
            {"id": 10, "bewerking": "Draaien", "parameters": {"Koelmiddeldruk": "40"}},
            {"id": 11, "bewerking": "Frezen", "parameters": {"Koelmiddeldruk": "70"}},
        ],
    })


def _tab():
    from components.beheer_parameters import parameters_tab
    parameters_tab()


def _start(db):
    from utils import gereedschap_opslag as op
    op.laad_tests.clear()
    op.laad_parameters.clear()
    at = AppTest.from_function(_tab, default_timeout=30)
    at.session_state["supabase"] = db
    at.run()
    assert not at.exception
    return at


def _knop(at, key):
    return next(b for b in at.button if b.key == key)


def test_lijst_per_bewerking():
    at = _start(_db())
    assert [e.label for e in at.expander] == [
        "Koelmiddeldruk (bar) · ingevuld in 1 test(s)", "Spaanbreker · ingevuld in 0 test(s)"]


def test_hernoemen_past_alleen_tests_van_die_bewerking_aan():
    db = _db()
    at = _start(db)
    at.text_input(key="par_naam_1").set_value("Koeldruk")
    at.text_input(key="par_eenheid_1").set_value("Bar")
    _knop(at, "par_opslaan_1").click().run()
    assert not at.exception
    assert db.tabellen["gereedschap_parameters"][0]["naam"] == "Koeldruk"
    assert db.tabellen["gereedschap_parameters"][0]["eenheid"] == "Bar"
    assert db.tabellen["gereedschap_testen"][0]["parameters"] == {"Koeldruk": "40"}
    assert db.tabellen["gereedschap_testen"][1]["parameters"] == {"Koelmiddeldruk": "70"}


def test_bestaande_naam_geweigerd():
    db = _db()
    at = _start(db)
    at.text_input(key="par_naam_2").set_value("koelmiddeldruk")
    _knop(at, "par_opslaan_2").click().run()
    assert "bestaat al" in at.warning[0].value
    assert db.tabellen["gereedschap_parameters"][1]["naam"] == "Spaanbreker"


def test_verwijderen_na_bevestiging_waarden_blijven():
    db = _db()
    at = _start(db)
    assert _knop(at, "par_weg_1").disabled
    at.checkbox(key="par_weg_zeker_1").check().run()
    _knop(at, "par_weg_1").click().run()
    assert [p["id"] for p in db.tabellen["gereedschap_parameters"]] == [2, 3]
    assert db.tabellen["gereedschap_testen"][0]["parameters"] == {"Koelmiddeldruk": "40"}


def test_andere_bewerking_kiezen():
    at = _start(_db())
    at.segmented_control(key="par_bewerking").set_value("Vertanden").run()
    assert "Nog geen extra parameters voor Vertanden." in at.info[0].value
