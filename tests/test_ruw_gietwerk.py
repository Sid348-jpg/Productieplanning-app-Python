# Vak "Ruw gietwerk" op de plattegrond verspaning (verzonnen voorbeeldartikelen).
from utils import ruw_gietwerk as rg
from utils.plattegrond_tekening import bovenaanzicht
from utils.stelling_indeling import controleer_drager, plek_info, zoek_locaties

PALLET = {"id": 1, "soort": "pallet", "artikelnummer": "E.R-VB1", "po_nummer": "", "aantal": 1}
INHOUD = {"RG-01-1": [PALLET], "RG-05-3": [dict(PALLET, id=2, artikelnummer="E.R-VB2")]}


def test_plekcodes():
    assert rg.plekcode(3, 2) == "RG-03-2"
    assert rg.ontleed("rg-03-2") == {"kolom": 3, "rij": 2}
    assert rg.ontleed("RG-13-1") is None and rg.ontleed("RG-01-4") is None and rg.ontleed("VSA-01-1") is None
    assert plek_info("RG-12-3")["soorten"] == ["pallet"] and plek_info("RG-13-1") is None


def test_breedte():
    assert rg.schoon_breed(None) == rg.BREED_STANDAARD == 6
    assert rg.schoon_breed(0) == 1 and rg.schoon_breed(99) == rg.BREED_MAX and rg.schoon_breed("8") == 8
    assert rg.bezet_buiten(INHOUD, 6) == [] and rg.bezet_buiten(INHOUD, 4) == ["RG-05-3"]
    assert rg.bezet_buiten({"RG-05-1": []}, 4) == []


def test_artikel_begint_met_er():
    assert controleer_drager("E.R-VB1", 1, "RG-01-1") == []
    assert controleer_drager(" e.r-vb ", 1, "RG-01-1") == []
    assert controleer_drager("VB-123", 1, "RG-01-1") == ["Op ruw gietwerk moet het artikelnummer beginnen met E."]
    assert controleer_drager("VB-123", 1, "HALF-01") == []  # andere plekken: elk artikel
    assert rg.gietwerk_artikelen(["VB-1", "E.R-2", "E.R-1", "ER-3", "F-4"]) == ["E.R-1", "E.R-2", "ER-3"]


def test_zoeken_vindt_pallets():
    assert zoek_locaties(INHOUD, "vb2") == {"RG-05-3"}
    assert {"RG-01-1", "RG-01-2", "RG-01-3"} <= zoek_locaties({}, "rg-01")


def test_tekening_pallets_klikbaar_en_breedte():
    html = bovenaanzicht(INHOUD, {"RG-01-1"}, 6)
    assert html.count('data-kies="bakken:RG"') == 18
    assert 'class="plek zoek" data-kies="bakken:RG"' in html and "E.R-VB1" in html
    assert "6 breed x 3 hoog · 2 bezet" in html
    smal = bovenaanzicht(INHOUD, set(), 4)
    assert smal.count('data-kies="bakken:RG"') == 12 and "1 bezet" in smal


def test_ur10_robots_en_volgorde_onderin():
    html = bovenaanzicht({})
    assert html.count("UR10 robot (werkt)") == 2 and html.count("KUKA robot (werkt)") == 1
    assert html.index("CTX400") < html.index("HEC500D 1") < html.index("breed looppad") < html.index("Ruw gietwerk")
    assert html.index("Ruw gietwerk") < html.index("Star SR38-2") < html.index("Star SR38-1") < html.index("Sprint 65-3")


def test_dashboard_breedte_instellen_alleen_met_vinkje():
    from pathlib import Path

    from streamlit.testing.v1 import AppTest

    from tests.nep_supabase import NepSupabase

    pagina = str(Path(__file__).resolve().parent.parent / "paginas" / "stellingen.py")

    def open_(mag_plaatsen):
        at = AppTest.from_file(pagina, default_timeout=60)
        at.session_state["supabase"] = NepSupabase({
            "verspaning_bundels": [], "verspaning_dragers": [], "bemet_aanpassingen": [],
            "ruw_gietwerk_instelling": [{"id": 1, "breed": 5}],
        })
        at.session_state["is_beheerder"] = False
        at.session_state["gebruiker"] = "collega@voorbeeld.nl"
        at.session_state["mag_stoppen"] = False
        at.session_state["mag_plaatsen"] = mag_plaatsen
        at.session_state["zichtbare_paginas"] = {"paginas/stellingen.py"}
        at.run()
        assert not at.exception, at.exception
        return at

    assert not [e for e in open_(False).expander if "Ruw gietwerk" in e.label]
    met = open_(True)
    assert [e for e in met.expander if "Ruw gietwerk" in e.label]
    assert met.number_input[0].value == 5
