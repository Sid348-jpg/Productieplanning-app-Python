# Tests voor de gekleurde rand om bakken op de parkeerplaatsen (utils/plek_prio.py). Verzonnen gegevens.
import pandas as pd

from utils.plattegrond_tekening import bovenaanzicht
from utils.plek_prio import merken_per_locatie
from utils.status import GEPLAND, GEREED
from utils.stelling_tekening import bakken_groot

VOORRAAD = [
    {"artikelnummer": "F.LEEG", "voorraad": 0, "minimum": 10},
    {"artikelnummer": "F.OP", "voorraad": 10, "minimum": 10},
    {"artikelnummer": "F.RUIM", "voorraad": 50, "minimum": 10},
]
PLANNING = pd.DataFrame(
    [
        ("100", "DR004", "F.RUIM", GEPLAND, "2026-48", 2, "01-12-2026"),   # volgende bewerking te laat
        ("101", "DR004", "F.LEEG", GEPLAND, "2026-52", 2, "20-12-2026"),   # urgent: prio
        ("102", "DR004", "F.RUIM", GEPLAND, "2026-52", 2, "20-12-2026"),   # geen haast
        ("103", "DR004", "F.LEEG", GEREED, "2026-52", 2, "01-12-2026"),    # niets meer te doen
        ("104", "DR004", "F.RUIM", GEREED, "2026-48", 2, "01-12-2026"),    # niets meer te doen, te laat
    ],
    columns=["productienummer", "plaats", "artikel", "app_status", "week", "uren", "startVolgend"],
)


def _bak(po, artikel):
    return {"soort": "bak", "po_nummer": po, "artikelnummer": artikel, "aantal": 1}


INHOUD = {
    "GEREED-1": [_bak("103", "F.LEEG")],
    "GEREED-2": [_bak("104", "F.RUIM")],
    "GEREED-3": [_bak("999", "F.OP")],  # niet (meer) in de planning
    "HALF-01": [_bak("101", "F.LEEG"), _bak("100", "F.RUIM")],  # dringendste wint
    "HALF-02": [_bak("101", "F.LEEG")],
    "WAS001-1": [_bak("102", "F.RUIM")],
    "GIET-1": [_bak("100", "F.RUIM")],  # geen parkeerplaats met rand
}


def test_merken_per_parkeerplek():
    merken = merken_per_locatie(INHOUD, PLANNING, pd.DataFrame(), VOORRAAD, {}, huidige_week="2026-52")
    assert merken == {"GEREED-1": "1", "GEREED-2": "!", "GEREED-3": "3", "HALF-01": "!", "HALF-02": "2"}  # de te late order heeft zelf al prio 1


def test_gestarte_bewerking_telt_niet_als_volgende():
    starts = pd.DataFrame([{"productieordernr": "100", "bewerkingsplaats": "DR004"}])
    merken = merken_per_locatie({"HALF-01": [_bak("100", "F.RUIM")]}, PLANNING, starts, VOORRAAD, {}, "2026-52")
    assert merken == {"HALF-01": "!"}  # geen volgende meer, order wel te laat


def test_rand_in_plattegrond_en_venster():
    assert "(achterstand)" in bovenaanzicht(INHOUD, merken={"GEREED-1": "!"})
    assert "(prio 2)" not in bovenaanzicht(INHOUD)
    groot = bakken_groot(["HALF-01", "HALF-02"], INHOUD, merken={"HALF-01": "2"})
    assert "Prio 2" in groot and groot.count("outline:") == 1
