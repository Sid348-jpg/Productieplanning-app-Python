from utils.stelling_indeling import NIVEAUS, REKKEN, alle_locaties, locaties_van, ontleed, zoek_locaties
from utils.stelling_tekening import bovenaanzicht, vooraanzicht

# Voorbeeldgegevens (verzonnen)
BAKKEN = {"VSA-01-1": {"artikelnummer": "VB-STAAF", "omschrijving": "Voorbeeld staaf", "aantal": 3}}


def test_locatiecodes():
    assert len(locaties_van("VSA")) == REKKEN["VSA"] * NIVEAUS
    assert len(alle_locaties()) == len(set(alle_locaties()))
    assert ontleed("vsa-02-3") == {"rek": "VSA", "vak": 2, "niveau": 3}
    assert ontleed("VSA-99-1") is None
    assert ontleed("VSA-01-9") is None
    assert ontleed("onzin") is None


def test_zoeken_op_artikel_en_locatie():
    assert zoek_locaties(BAKKEN, "staaf") == {"VSA-01-1"}
    assert zoek_locaties(BAKKEN, "vsb-02") == {f"VSB-02-{n}" for n in range(1, NIVEAUS + 1)}
    assert zoek_locaties(BAKKEN, "  ") == set()


def test_bovenaanzicht_machines_en_stellingen():
    html = bovenaanzicht(BAKKEN)
    assert 'data-kies="rek:VSA"' in html and 'data-kies="rek:VSB"' in html
    assert f"1 van {len(alle_locaties())} plekken bezet" in html
    assert html.index("HEC500D 2") < html.index("H50-3") < html.index("H50-2") < html.index("H50-1")
    assert html.index("Sprint 65-3") < html.index("Sprint 65-1") < html.index("Sprint 50")
    assert html.index("P90") < html.index("P60") < html.index("P200")
    assert "Star SR38-2" in html and "nog niet ingetekend" in html
    assert "treffer" in bovenaanzicht(BAKKEN, {"VSA-01-1"})


def test_vooraanzicht_klikbaar_en_tekst_veilig():
    html = vooraanzicht("VSA", {"VSA-01-1": {"artikelnummer": "<b>VB</b>", "omschrijving": "", "aantal": 1}})
    assert 'data-kies="loc:VSA-01-1"' in html and f'data-kies="loc:VSA-04-{NIVEAUS}"' in html
    assert "<b>VB</b>" not in html and "&lt;b&gt;VB&lt;/b&gt;" in html
