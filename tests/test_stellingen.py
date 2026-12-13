from utils.stelling_indeling import (
    NIVEAUS, REKKEN, alle_locaties, bundel_kenmerk, bundel_regels, controleer_bundel, locaties_van, ontleed,
    zoek_locaties,
)
from utils.plattegrond_tekening import bovenaanzicht
from utils.stelling_tekening import vooraanzicht

# Voorbeeldgegevens (verzonnen)
BUNDEL = {"id": 1, "artikelnummer": "", "omschrijving": "", "materiaalsoort": "C45", "po_nummer": "PO-VB-1",
          "diameter": 60, "lengte": 6000, "aantal": 12}
TWEEDE = {"id": 2, "artikelnummer": "VB-ART", "omschrijving": "", "materiaalsoort": "42CrMo4", "po_nummer": "",
          "diameter": 25, "lengte": 3000, "aantal": 7}
BAKKEN = {"VSA-01-1": [BUNDEL, TWEEDE]}


def test_locatiecodes():
    assert REKKEN["VSA"] == 6 and NIVEAUS == 6
    assert len(locaties_van("VSA")) == 36
    assert len(alle_locaties()) == len(set(alle_locaties()))
    assert ontleed("vsa-02-3") == {"rek": "VSA", "vak": 2, "niveau": 3}
    assert ontleed("VSA-06-6") is not None
    assert ontleed("VSA-07-1") is None
    assert ontleed("VSA-01-7") is None
    assert ontleed("onzin") is None


def test_zoeken_op_soort_diameter_en_locatie():
    assert zoek_locaties(BAKKEN, "c45") == {"VSA-01-1"}
    assert zoek_locaties(BAKKEN, "Ø60") == {"VSA-01-1"}
    assert zoek_locaties(BAKKEN, "60") == {"VSA-01-1"}
    assert zoek_locaties(BAKKEN, "6") == set()
    assert zoek_locaties(BAKKEN, "po-vb") == {"VSA-01-1"}
    assert zoek_locaties(BAKKEN, "crmo") == {"VSA-01-1"}
    assert zoek_locaties(BAKKEN, "vsb-02") == {f"VSB-02-{n}" for n in range(1, NIVEAUS + 1)}
    assert zoek_locaties(BAKKEN, "  ") == set()


def test_bundel_regels_en_controle():
    assert bundel_regels(BUNDEL) == ("Ø60 C45", "12 st · 6 m")
    assert bundel_kenmerk(BUNDEL) == "PO PO-VB-1"
    assert bundel_kenmerk(TWEEDE) == "art. VB-ART"
    assert bundel_regels({"diameter": 25.5, "materiaalsoort": "", "aantal": 3, "lengte": 2500}) == ("Ø25.5", "3 st · 2.5 m")
    assert controleer_bundel("C45", 60, 6000, 12) == []
    assert len(controleer_bundel("", 0, 0, 0)) == 4
    assert controleer_bundel("C45", 60, 7000, 1) == ["Langer dan 6 m past niet in de stelling."]


def test_bovenaanzicht_echte_plattegrond():
    html = bovenaanzicht(BAKKEN)
    assert "<svg" in html and "min-width:1100px" in html
    assert 'data-kies="rek:VSA"' in html and 'data-kies="rek:VSB"' in html
    assert html.index("HEC500D 2") < html.index("H50-3") < html.index("H50-2") < html.index("H50-1")
    assert html.index("Sprint 65-3") < html.index("Sprint 65-1") < html.index("Sprint 50")
    assert html.index("P200") < html.index("P90") < html.index("P60")  # bovenste rij P200, onder P90 en P60
    assert html.index("Star SR38-2") < html.index("Star SR38-1") and html.count("DR0043") >= 2
    # werkende robots bewegen (arm 3x + product): 2 KUKA en 4 UR10
    assert html.count("<animateTransform") == 6 * 4
    assert html.count("UR10 robot (werkt)") == 4
    # UR10 boven de SR38-2 en 65-3, onder de SR38-1 en 65-2
    assert html.index("Draaibank") < html.index("Freesbank") < html.index("breed looppad") < html.index("Ruw gietwerk")
    assert "KUKA robot (later)" in html and "Halffabricaten" in html and "Gietwerk te wassen" in html
    assert '"rek zoek"' in bovenaanzicht(BAKKEN, {"VSA-01-1"})


def test_vooraanzicht_klikbaar_en_tekst_veilig():
    html = vooraanzicht("VSA", {"VSA-01-1": [{"materiaalsoort": "<b>X</b>", "diameter": 40, "lengte": 3000, "aantal": 1}]})
    assert 'data-kies="loc:VSA-01-1"' in html and 'data-kies="loc:VSA-06-6"' in html
    assert "<b>X</b>" not in html and "&lt;b&gt;X&lt;/b&gt;" in html
    assert "1 × 3 m" in html


def test_vooraanzicht_meerdere_bundels_als_cirkels():
    html = vooraanzicht("VSA", BAKKEN)
    assert html.count("<circle") == 12 + 7
    assert "PO PO-VB-1" in html and "art. VB-ART" in html
    veel = vooraanzicht("VSA", {"VSA-01-1": [{**BUNDEL, "aantal": 500}]})
    assert veel.count("<circle") == 40
