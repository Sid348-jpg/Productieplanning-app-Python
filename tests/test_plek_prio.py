# Tests voor de gekleurde rand om bakken op de parkeerplaatsen (utils/plek_prio.py). Verzonnen gegevens.
import pandas as pd

from utils.plattegrond_tekening import bovenaanzicht
from utils.plek_prio import achterstand_tekst, merken_per_locatie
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
    merken, _ = merken_per_locatie(INHOUD, PLANNING, pd.DataFrame(), VOORRAAD, {}, huidige_week="2026-52")
    assert merken == {"GEREED-1": "1", "GEREED-2": "!1", "GEREED-3": "3", "HALF-01": "!1", "HALF-02": "2"}  # de te late order heeft zelf al prio 1


def test_gestarte_bewerking_telt_niet_als_volgende():
    starts = pd.DataFrame([{"productieordernr": "100", "bewerkingsplaats": "DR004"}])
    merken, _ = merken_per_locatie({"HALF-01": [_bak("100", "F.RUIM")]}, PLANNING, starts, VOORRAAD, {}, "2026-52")
    assert merken == {"HALF-01": "!1"}  # geen volgende meer, order wel te laat


def test_rand_in_plattegrond_en_venster():
    assert "(achterstand 2)" in bovenaanzicht(INHOUD, merken={"GEREED-1": "!2"})
    assert "(prio 2)" not in bovenaanzicht(INHOUD)
    groot = bakken_groot(["HALF-01", "HALF-02"], INHOUD, merken={"HALF-01": "2"})
    assert "Prio 2" in groot and groot.count("outline:") == 1


def _late_bakken(handmatig):
    planning = pd.DataFrame(
        [("201", "DR004", "10-12-2026"), ("202", "FR001", "01-12-2026"), ("203", "DR004", "05-12-2026")],
        columns=["productienummer", "plaats", "startVolgend"],
    ).assign(artikel="F.RUIM", app_status=GEPLAND, week="2026-49", uren=2)
    inhoud = {"HALF-01": [_bak("201", "F.RUIM")], "HALF-02": [_bak("203", "F.RUIM"), _bak("202", "F.RUIM")],
              "HALF-03": [_bak("203", "F.RUIM")], "P200-1": [_bak("201", "F.RUIM")]}
    return inhoud, *merken_per_locatie(inhoud, planning, pd.DataFrame(), VOORRAAD, handmatig, "2026-52")


def test_volgorde_achterstand_vroegste_start_eerst_per_parkeerplaats():
    inhoud, merken, achterstand = _late_bakken({})
    assert merken == {"HALF-01": "!3", "HALF-02": "!1", "HALF-03": "!2", "P200-1": "!1"}
    assert achterstand_tekst(achterstand, "HALF-02", "203") == "als 2e pakken · geplande start 05-12-2026 op DR004"
    assert achterstand_tekst(achterstand, "HALF-02", "999") == ""
    groot = bakken_groot(["HALF-02"], inhoud, merken=merken, achterstand=achterstand)
    assert ">!1</b>" in groot and "als 1e pakken" in groot and "als 2e pakken" in groot


def test_volgorde_achterstand_handmatige_prio_telt():
    _, merken, _ = _late_bakken({("201", "DR004"): 1, ("202", "FR001"): 0})
    assert merken == {"HALF-01": "!1", "HALF-02": "!2", "HALF-03": "!2", "P200-1": "!1"}


def test_teken_groot_op_de_bak_bij_wassen_en_gereed():
    for plek in ("HALF-01", "P200-1", "WAS001-1", "GEREED-1"):
        tekening = bovenaanzicht({plek: [_bak("1", "F.LEEG"), _bak("2", "F.OP")]}, merken={plek: "!2"})
        teken = tekening[:tekening.index(">!2</text>")].rsplit("<text", 1)[1]
        assert 'font-size="13"' in teken
        assert ">+1</text>" in tekening
