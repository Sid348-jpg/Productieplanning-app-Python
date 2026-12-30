# Tests voor bakken automatisch parkeren na gereedmelden (utils/auto_parkeren.py). Verzonnen gegevens.
import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

from tests.nep_supabase import NepSupabase, _RpcAntwoord
from tests.test_afkeur_popup import _pagina_wassen
from utils import auto_parkeren as ap


def _b(nr, plaats, start="", gereed=False):
    return nr, plaats, start, gereed


ROUTE = [_b("900100/030", "WAS002"), _b("900100/010", "DR004"), _b("900100/020", "VT002"), _b("900200/015", "VT003")]


@pytest.mark.parametrize("volgende, groep", [
    ("VT002", "P200"), ("VT003", "HALF"), ("VT004", "HALF"), ("WAS001", "WAS001"), ("WAS002", "WAS001"),
    ("FR001", None), ("BR001", None),
])
def test_parkeerplaats_van_volgende_bewerking(volgende, groep):
    route = [_b("1/010", "DR001"), _b("1/020", volgende)]
    assert ap.bepaal_doel(route, "1/010", "DR001") == (groep and (groep, "1/020"))


def test_stapnummer_bepaalt_de_volgorde():
    assert ap.bepaal_doel(ROUTE, "900100/010", "dr004") == ("P200", "900100/020")
    assert ap.bepaal_doel(ROUTE, "900100/020", "VT002") == ("WAS001", "900100/030")
    assert ap.bepaal_doel(ROUTE, "900100/030", "WAS002") == ("GEREED", "900100/030")  # niets meer na wassen


def test_gereed_overslaan_en_al_gestart_niet_plaatsen():
    klaar = [_b("1/010", "DR004"), _b("1/020", "VT002", gereed=True), _b("1/030", "WAS001")]
    assert ap.bepaal_doel(klaar, "1/010", "DR004") == ("WAS001", "1/030")
    assert ap.bepaal_doel(ROUTE, "900100/010", "DR004", {("900100", "VT002")}) is None


def test_zelfde_nummer_dan_startdatum_en_niet_gokken():
    route = [_b("1/001", "DR004", "01-12-2026"), _b("1/001", "WAS001", "09-12-2026"), _b("1/001", "VT003", "04-12-2026")]
    assert ap.bepaal_doel(route, "1/001", "DR004") == ("HALF", "1/001")
    assert ap.bepaal_doel([_b("1/001", "DR004"), _b("1/001", "VT003")], "1/001", "DR004") is None
    assert ap.bepaal_doel([_b("1/020", "VT003")], "1/010", "DR004") is None  # eigen bewerking onbekend


def test_eigen_bewerking_al_uit_de_planning_komt_uit_bewaarde_route():
    routes = [{"po": "1", "ops": [{"plaats": "DR001", "start": "2026-12-07"}, {"plaats": "VT002", "start": "2026-12-15"}]}]
    planning = [_b("1", "VT002", "15-12-2026")]
    aangevuld = ap.met_eigen_stap(planning, "1", "DR001", routes)
    assert ap.bepaal_doel(aangevuld, "1", "DR001", artikel="F.VB.CH") == ("P200", "1")
    assert ap.met_eigen_stap(planning, "1", "DR004", routes) == planning  # onbekend: niet gokken


def test_frezen_naar_wassen_blijft_handmatig():
    assert ap.bepaal_doel([_b("1/010", "FR001"), _b("1/020", "WAS001")], "1/010", "FR001") is None


def _doel(artikel, plaats, *na, **kw):
    route = [_b("1/010", plaats)] + [_b(f"1/0{i}0", p) for i, p in enumerate(na, start=2)]
    return ap.bepaal_doel(route, "1/010", plaats, artikel=artikel, **kw)


def test_ih_eerst_wassen_dan_ub():
    assert _doel("F.VB.IH", "VT002", "WAS001") == ("WAS001", "1/020")
    assert _doel("F.VB.SL06IH", "WAS001") == ("UBH", "1/010")
    assert _doel("F.VB.IH", "WAS001", "VT003") == ("HALF", "1/020")  # tussentijds wassen
    assert _doel("F.VB.IH", "VT002") is None  # geen wassen in de planning: niet gokken


def test_ch_na_vertanden_naar_ub_zonder_wassen():
    assert _doel("F.VB.CH", "VT002") == _doel("F.VB.CH", "VT002", "WAS001") == ("UBH", "1/010")
    assert _doel("F.VB.CH", "VT002", "VT003") == ("HALF", "1/020")
    assert _doel("F.VB.CH", "WAS001") is None


def test_ez_na_laatste_bewerking_naar_verzinken():
    assert _doel("F.VB.EZ", "DR004") == _doel("F.VB.EZ_A", "DR004", "WAS002") == ("UBV", "1/010")
    assert _doel("F.VB.EZ", "DR004", "VT002") == ("P200", "1/020")


def test_al_besteld_komt_niet_meer_op_parkeerplaats_ub():
    assert _doel("F.VB.CH", "VT002", besteld=True) is None
    assert ap.al_besteld([{"besteld_ja": True}]) and not ap.al_besteld([{"besteld_ja": False}]) and not ap.al_besteld(None)


def test_gewone_order_naar_gereed_na_wassen():
    assert _doel("F.VB", "WAS001") == _doel("F.VB", "WAS001", "CONT01") == ("GEREED", "1/010")  # controle telt niet
    assert _doel("F.VB", "WAS001", "BR001") is None
    assert _doel("F.VB", "VT002") is None


def test_kies_plek_eerst_leeg_dan_minst_vol():
    assert ap.kies_plek("HALF", ["HALF-01"]) == "HALF-02"
    vol = [f"P200-{i}" for i in range(1, 9)]
    assert ap.kies_plek("P200", vol + ["P200-1"]) == "P200-2"


class _Db(NepSupabase):
    antwoord = True

    def rpc(self, naam, gegevens=None):
        self.aanroepen = getattr(self, "aanroepen", []) + [(naam, gegevens)]
        if isinstance(self.antwoord, Exception):
            raise self.antwoord
        return _RpcAntwoord(self.antwoord)


def _wassen(antwoord=True, aantal=3, gereed=True):
    st.cache_data.clear()
    db = _Db({"afkeur_registraties": [], "order_starts": [], "verspaning_dragers": [{"locatie": "HALF-01"}],
              "gegevens": [{"naam": "weekbezetting", "bijgewerkt": "2026-12-28T10:00:00+00:00", "data": [
                  {"productienummer": "500/010", "plaats": "WAS001", "artikel": "ART500", "week": "2026-52", "uren": 1},
                  {"productienummer": "500/020", "plaats": "VT003", "artikel": "ART500", "week": "2026-52", "uren": 1},
              ]}]})
    db.antwoord = antwoord
    at = AppTest.from_function(_pagina_wassen, default_timeout=30)
    at.session_state["supabase"] = db
    at.session_state["open_afkeur"] = {
        "productieordernr": "500/010", "artikelnummer": "ART500", "bewerkingsplaats": "WAS001",
        "machine": "WAS001", "operator": "Jan",
    }
    at.run()
    assert not at.exception
    at.number_input(key="ap_goed").set_value(100)
    at.number_input(key="ap_bakken").set_value(aantal)
    at.checkbox(key="ap_gereed").set_value(gereed)
    next(b for b in at.button if b.label == "Opslaan").click().run()
    assert not at.exception and not at.error
    assert len(db.tabellen["afkeur_registraties"]) == 1  # gereedmelden lukt altijd
    return getattr(db, "aanroepen", []), at.session_state["melding_planning"]


@pytest.fixture(autouse=True)
def meldingen(monkeypatch):
    verstuurd = []
    monkeypatch.setattr(ap.vertand_melding, "stuur_melding", lambda *a: verstuurd.append(a[1:5]))
    monkeypatch.setattr(ap.gereed_melding, "stuur_melding", lambda *a: verstuurd.append(a[1:5]))
    return verstuurd


def test_gereedmelden_zet_bakken_neer_en_stuurt_melding(meldingen):
    aanroepen, melding = _wassen()
    assert aanroepen == [("zet_bak_na_gereed", {
        "p_locatie": "HALF-02", "p_artikel": "ART500", "p_po_nummer": "500/020", "p_aantal": 3})]
    assert "3 bakken op HALF-02 (Halffabricaten)" in melding
    assert meldingen == [("HALF-02", "ART500", "500/020", 3)]


def test_niet_gereed_of_nul_bakken_plaatst_niets(meldingen):
    assert _wassen(gereed=False)[0] == []
    assert _wassen(aantal=0)[0] == []
    assert meldingen == []


def test_al_geplaatst_of_functie_ontbreekt(meldingen):
    assert "stond al op een parkeerplaats" in _wassen(antwoord=False)[1]
    assert "zet ze zelf op Halffabricaten" in _wassen(antwoord=Exception("functie bestaat niet"))[1]
    assert meldingen == []


def test_gereed_product_meldt_controleurs_en_ub_niemand(meldingen):
    db = _Db({"verspaning_dragers": []})
    assert "op GEREED-1 (Gereed product)" in ap.zet_neer(db, ("GEREED", "1/010"), "F.VB", 2)
    assert meldingen == [("GEREED-1", "F.VB", "1/010", 2)]
    assert "op UBH-1 (UB Harderij)" in ap.zet_neer(db, ("UBH", "1/010"), "F.VB.CH", 1)
    assert len(meldingen) == 1


def test_parkeerplaatsen_ub_zijn_aan_te_tikken():
    from utils.plattegrond_tekening import bovenaanzicht
    tekening = bovenaanzicht({"UBH-1": [{"soort": "bak", "artikelnummer": "F.VB.CH", "aantal": 1}]})
    assert 'data-kies="bakken:UBH"' in tekening and 'data-kies="bakken:UBV"' in tekening
