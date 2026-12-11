# Rooktest: pagina Gereedschapskosten (alleen met toegang), kosten uit de benchmarks.
# Nep-database, nooit de echte Supabase; alle bedragen zijn verzonnen.
from pathlib import Path

from streamlit.testing.v1 import AppTest

from tests.nep_supabase import NepSupabase
from utils.gereedschap_opslag import laad_tests

PAGINA = str(Path(__file__).resolve().parent.parent / "paginas" / "gereedschap_kosten.py")
ORDERS = {"naam": "orders", "bijgewerkt": "2026-12-01T08:00:00+00:00", "data": [
    {"ordernummer": "100", "artikelnummer": "F.1001", "omschrijving": "As", "productiestatus": "10 van 100 gereed"},
    {"ordernummer": "200", "artikelnummer": "F.9999", "omschrijving": "Bus", "productiestatus": "3 van 5 gereed"},
]}
TESTS = [{"id": 1, "aangemaakt": "2026-12-01", "artikelnummer": "F.1001", "is_benchmark": True,
          "bewerking": "Draaien", "soort_bewerking": "Voordraaien", "prijs": 4, "aantal_snijkanten": 2,
          "standtijd": 1, "standtijd_eenheid": "stuks"}]


def _start(**sessie):
    laad_tests.clear()
    at = AppTest.from_file(PAGINA, default_timeout=30)
    at.session_state["supabase"] = NepSupabase({"gegevens": [ORDERS], "gereedschap_testen": TESTS})
    for k, v in sessie.items():
        at.session_state[k] = v
    return at.run()


def test_zonder_toegang_geen_bedragen():
    at = _start()
    assert at.error and "geen toegang" in at.error[0].value


def test_kosten_per_order_uit_benchmark():
    at = _start(heeft_kosten_toegang=True)
    assert not at.exception, at.exception
    tabel = at.dataframe[0].value
    assert tabel["Order"].tolist() == ["100"]
    assert tabel["Kosten"].tolist() == [20.0]  # 4 / 2 snijkanten / 1 stuk = 2 per stuk x 10 gereed
    assert "1 van 2" in at.metric[1].value
