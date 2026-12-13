# Vak "Ruw gietwerk" op de plattegrond verspaning (verzonnen voorbeeldartikelen).
from unittest.mock import patch

from utils import ruw_gietwerk as rg
from utils.plattegrond_tekening import bovenaanzicht

PALLETS = {"RG-01-1": {"artikelnummer": "E.R-VB1"}, "RG-05-3": {"artikelnummer": "e.r-vb2"}}


def test_plekcodes():
    assert rg.plekcode(3, 2) == "RG-03-2"
    assert len(rg.plekken(6)) == 18 and len(set(rg.plekken(6))) == 18
    assert rg.ontleed("rg-03-2", 6) == {"kolom": 3, "rij": 2}
    assert rg.ontleed("RG-07-1", 6) is None and rg.ontleed("RG-07-1", 7) is not None
    assert rg.ontleed("RG-01-4", 6) is None and rg.ontleed("VSA-01-1", 6) is None and rg.ontleed("onzin", 6) is None


def test_breedte():
    assert rg.schoon_breed(None) == rg.BREED_STANDAARD == 6
    assert rg.schoon_breed(0) == 1 and rg.schoon_breed(99) == rg.BREED_MAX and rg.schoon_breed("8") == 8
    assert rg.bezet_buiten(PALLETS, 6) == [] and rg.bezet_buiten(PALLETS, 4) == ["RG-05-3"]


def test_artikel_begint_met_er():
    assert rg.controleer_artikel("E.R-VB1") == "" and rg.controleer_artikel(" e.r-vb ") == ""
    assert rg.controleer_artikel("") and rg.controleer_artikel("VB-123")
    assert rg.gietwerk_artikelen(["VB-1", "E.R-2", "E.R-1", "ER-3"]) == ["E.R-1", "E.R-2"]


def test_zoeken():
    assert rg.zoek_pallets(PALLETS, "vb2") == {"RG-05-3"}
    assert rg.zoek_pallets(PALLETS, "deksel", {"E.R-VB1": "Deksel voorbeeld"}) == {"RG-01-1"}
    assert rg.zoek_pallets(PALLETS, "rg-01") == {"RG-01-1"}
    assert rg.zoek_pallets(PALLETS, " ") == set()


def test_tekening_pallets_klikbaar():
    html = bovenaanzicht({}, {"RG-01-1"}, PALLETS, 6)
    assert html.count('data-kies="rg:') == 18
    assert 'class="plek zoek" data-kies="rg:RG-01-1"' in html and "E.R-VB1" in html
    assert "6 breed x 3 hoog · 2 bezet" in html
    smal = bovenaanzicht({}, set(), PALLETS, 4)
    assert smal.count('data-kies="rg:') == 12 and "1 bezet" in smal
    assert bovenaanzicht({}, set(), {"RG-01-1": {"artikelnummer": "<b>"}}).count("<b>") == 0  # escapen


def test_vinkje_mag_gietwerk_standaard_nee():
    from utils import gebruikers

    with patch.object(gebruikers, "_laad_eigen", return_value={"paginas": [], "mag_stoppen": True}):
        assert gebruikers.eigen_mag_gietwerk("a@b.nl") is False
    with patch.object(gebruikers, "_laad_eigen", return_value={"paginas": [], "mag_gietwerk": True}):
        assert gebruikers.eigen_mag_gietwerk("a@b.nl") is True
    with patch.object(gebruikers, "_laad_eigen", side_effect=RuntimeError("geen tabel")):
        assert gebruikers.eigen_mag_gietwerk("a@b.nl") is False


def _pagina(mag_gietwerk, tabellen):
    from streamlit.testing.v1 import AppTest

    from tests.nep_supabase import NepSupabase

    at = AppTest.from_file("../paginas/stellingen.py", default_timeout=30)
    at.session_state["supabase"] = NepSupabase(tabellen)
    at.session_state["gebruiker"] = "test@voorbeeld.nl"
    at.session_state["is_beheerder"] = False
    at.session_state["mag_gietwerk"] = mag_gietwerk
    at.run()
    assert not at.exception, at.exception
    return at


def test_pagina_laadt_met_en_zonder_vinkje():
    tabellen = {"verspaning_bundels": [], "ruw_gietwerk_pallets": [{"plek": "RG-01-1", "artikelnummer": "E.R-VB1"}],
                "ruw_gietwerk_instelling": [{"id": 1, "breed": 5}], "gegevens": []}
    zonder = _pagina(False, tabellen)
    assert not [e for e in zonder.expander if "Ruw gietwerk" in e.label]
    met = _pagina(True, tabellen)
    assert [e for e in met.expander if "Ruw gietwerk" in e.label]
    assert met.number_input[0].value == 5
