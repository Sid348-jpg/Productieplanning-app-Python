# TV-weergave (paginas/tv.py): alleen kijken, niets wijzigen.
from pathlib import Path

from streamlit.testing.v1 import AppTest

from tests.nep_supabase import NepSupabase

PAGINA = str(Path(__file__).resolve().parent.parent / "paginas" / "tv.py")
BAK = {"id": 5, "locatie": "HALF-01", "soort": "bak", "artikelnummer": "VB-HALF", "po_nummer": "PO-VB-9", "aantal": 2}


def _tv(venster=None):
    at = AppTest.from_file(PAGINA, default_timeout=60)
    at.session_state["supabase"] = NepSupabase({"verspaning_bundels": [], "verspaning_dragers": [BAK]})
    at.session_state["gebruiker"] = "tv@voorbeeld.nl"
    # ook met alle rechten mag hier niets gewijzigd kunnen worden
    at.session_state["is_beheerder"] = True
    at.session_state["mag_stoppen"] = True
    at.session_state["mag_plaatsen"] = True
    if venster:
        at.session_state["open_venster"] = venster
    return at.run()


def _niets_te_wijzigen(at):
    assert not at.exception
    assert not at.button and not at.text_input and not at.number_input and not at.checkbox


def test_tv_laadt_en_heeft_geen_knoppen():
    at = _tv()
    _niets_te_wijzigen(at)
    assert not at.warning


def test_vensters_alleen_kijken():
    for naam, gegevens in (("tv_machine", {"naam": "H50-1"}), ("tv_locatie", {"code": "HALF-01"}),
                           ("tv_bakken", {"groep": "HALF"}), ("tv_rek", {"rek": "VSA"})):
        _niets_te_wijzigen(_tv({"naam": naam, "gegevens": gegevens}))


def test_venster_toont_inhoud_van_de_plek():
    at = _tv({"naam": "tv_locatie", "gegevens": {"code": "HALF-01"}})
    assert any("VB-HALF" in m.value for m in at.markdown)
