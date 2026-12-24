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
    # alleen bladeren: een order openen en terug
    assert all(b.key.startswith("ks_knop_tv_") or b.key == "tv_terug" for b in at.button)
    assert not at.text_input and not at.number_input and not at.checkbox


def test_tv_laadt_en_heeft_geen_invoer():
    at = _tv()
    _niets_te_wijzigen(at)
    assert not at.warning


def test_vensters_alleen_kijken():
    for naam, gegevens in (("tv_machine", {"machine": "H50-1"}), ("tv_locatie", {"code": "HALF-01"}),
                           ("tv_bakken", {"groep": "HALF"}), ("tv_rek", {"rek": "VSA"})):
        _niets_te_wijzigen(_tv({"naam": naam, "gegevens": gegevens}))


def test_venster_toont_inhoud_van_de_plek():
    at = _tv({"naam": "tv_locatie", "gegevens": {"code": "HALF-01"}})
    assert any("VB-HALF" in m.value for m in at.markdown)


START = {"productieordernr": "900001", "artikelnummer": "VB-HALF", "bewerkingsplaats": "FR001", "machine": "FR001",
         "operator": "Voorbeeld Operator", "gestart_op": "2026-12-01T08:00:00+00:00", "gestopt_op": None}


def test_order_toont_wie_gestart_heeft_en_de_voorraad(monkeypatch):
    from utils import opslag

    echt = opslag.laad_gegevens
    voorraad = [{"artikelnummer": "VB-HALF", "omschrijving": "Voorbeeld", "voorraad": 10, "reserveringen": 4,
                 "minimum": 2, "kostprijs": 99}]
    monkeypatch.setattr("utils.plattegrond_gegevens.laad_gegevens",
                        lambda soort: (voorraad, None) if soort == "voorraad" else echt(soort))
    at = AppTest.from_file(PAGINA, default_timeout=60)
    at.session_state["supabase"] = NepSupabase(
        {"verspaning_bundels": [], "verspaning_dragers": [], "order_starts": [START]})
    at.session_state["open_venster"] = {"naam": "tv_order", "gegevens": {"order": "900001", "artikel": "VB-HALF"}}
    at.run()
    _niets_te_wijzigen(at)
    assert any("Voorbeeld Operator" in h.proto.body for h in at.get("html"))
    assert [(m.label, m.value) for m in at.metric] == [
        ("Voorraad", "10"), ("Gereserveerd", "4"), ("Beschikbaar", "6"), ("Minimum", "2")]


def test_orderkaart_apart_aan_te_tikken_alleen_op_de_tv():
    from utils.plattegrond_tekening import bovenaanzicht

    toestand = {"H50-1": {"lamp": "#000", "orders": [("900001", "VB-HALF")]}}
    assert 'data-kies="order:H50-1:0"' in bovenaanzicht({}, toestand=toestand, kaart_apart=True)
    assert 'data-kies="order:' not in bovenaanzicht({}, toestand=toestand)
