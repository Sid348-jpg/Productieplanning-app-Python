# Tests voor de uitbesteding (harderij, verzinken) uit TOTINKOOP_UB_*.txt.
# Voorbeeldregels met verzonnen nummers en bedragen; Supabase wordt niet gebruikt.
import datetime as dt

import auto_import
from utils.importeren import (
    bewerking_van,
    is_uitbesteding_lijst,
    lees_inkoop,
    lees_uitbesteding,
)
from utils.orders_kaarten import order_tegel
from utils.uitbesteding import harderij_volgens_artikel, open_per_order, uitbesteed_tekst
import pandas as pd

KOLOMMEN = ["Ontvangen", "Kostensoort", "Productienr", "Ink.nr.", "Omschrijving", "Bestelhoeveelheid",
            "Datum ingevoerd", "Datum verwacht", "Ontv.Hvh", "Datum ontvangen", "Leverancier"]


def maak_tekst(regels):
    """Bemet schrijft de kolommen onder elkaar uitgelijnd; dat bootsen we hier na."""
    breedte = [max(len(k), *(len(r[i]) for r in regels)) + 2 for i, k in enumerate(KOLOMMEN)]
    rij = lambda waarden: "".join(w.ljust(b) for w, b in zip(waarden, breedte))
    return "\n".join([rij(KOLOMMEN)] + [rij(r) for r in regels])


TEKST = maak_tekst([
    ["J", "3012", "11111111/001", "2600001", "Inductie harden 57HRC", "100,0000",
     "26-05-2025 07:39:17", "15-08-2025", "100,0000", "12-08-2025", "Sabo"],
    ["N", "3012", "22222222", "2600002", "Inzetharden 0,3mm", "50,0000",
     "27-10-2026 14:38:54", "11-01-2027", "0,0000", "", "Bodycote"],
    ["N", "3070", "44444444", "", 'Elektrolytisch verzinken 5-8µm "Hangwerk"', "250,0000",
     "29-06-2026 16:14:21", "31-07-2026", "0,0000", "", "Chromolux"],
    ["N", "3011", "33333333", "2600003", "Staal rond", "10,0000",
     "27-10-2026 14:38:54", "11-01-2027", "0,0000", "", "Staalhandel"],
])


def test_bestandsnaam_herkent_uitbesteding():
    assert is_uitbesteding_lijst("TOTINKOOP_UB_IH.txt")
    assert is_uitbesteding_lijst("TOTINKOOP_UB_B.txt")
    assert not is_uitbesteding_lijst("TOTINKOOP.txt")


def test_auto_import_stuurt_uitbesteding_niet_naar_inkoop():
    assert auto_import.herken_soort(TEKST, "TOTINKOOP_UB_B.txt") == "uitbesteding"
    assert auto_import.herken_soort(TEKST, "TOTINKOOP.txt") == "inkoop"


def test_bewerking_splitsen():
    assert bewerking_van("Inductie harden 57HRC") == "Harderij"
    assert bewerking_van("Inzetharden 0,3mm 58HRC") == "Harderij"
    assert bewerking_van("Verzinken blauw") == "Verzinken"
    assert bewerking_van("Slijpen") == "Overig"


def test_uitbesteding_lezen():
    regels = {r["productienummer"]: r for r in lees_uitbesteding(TEKST)}
    assert set(regels) == {"11111111", "22222222", "44444444"}  # 3011 hoort er niet bij
    klaar, open_ = regels["11111111"], regels["22222222"]
    assert klaar["open"] is False and klaar["ontvangen"] == "2025-08-12"
    assert klaar["leverancier"] == "Sabo" and klaar["verwacht"] == "2025-08-15"
    assert open_["open"] is True and open_["bewerking"] == "Harderij"
    assert open_["verwacht"] == "2027-01-11" and open_["aantal"] == 50.0
    verz = regels["44444444"]
    assert verz["bewerking"] == "Verzinken" and verz["besteld_ja"] is False and verz["inkoopnummer"] == ""
    assert verz["sleutel"] == '44444444|Elektrolytisch verzinken 5-8µm "Hangwerk"'  # blijft gelijk na bestellen
    assert "prijs" not in " ".join(open_)  # geen prijzen bewaard


def test_inkoop_slaat_uitbesteding_over():
    assert [r["productienummer"] for r in lees_inkoop(TEKST)] == ["33333333"]


def test_zelfde_bewerking_twee_keer_blijft_twee_regels():
    tekst = maak_tekst([
        ["N", "3070", "55555555", "", "Verzinken", "1,0000", "", "", "0,0000", "", "X"],
        ["N", "3070", "55555555", "", "Verzinken", "1,0000", "", "", "0,0000", "", "X"],
    ])
    assert len(lees_uitbesteding(tekst)) == 2


def test_tekst_en_te_laat():
    regels = [{"bewerking": "Harderij", "leverancier": "Bodycote", "verwacht": "2027-01-11"}]
    assert uitbesteed_tekst(regels, dt.date(2027, 1, 1)) == ("Uitbesteed: Harderij bij Bodycote, verwacht 11-01-2027", False)
    assert uitbesteed_tekst(regels, dt.date(2027, 1, 12))[1] is True
    assert uitbesteed_tekst([]) == ("", False)
    # Besteld = N: de inkoopdatum telt niet, ook niet voor 'te laat'
    nog_niet = [{"bewerking": "Verzinken", "leverancier": "Chromolux", "verwacht": "2020-01-01", "besteld_ja": False}]
    assert uitbesteed_tekst(nog_niet) == ("Daarna uitbesteden: Verzinken bij Chromolux", False)
    allebei = nog_niet + regels
    assert uitbesteed_tekst(allebei, dt.date(2027, 1, 1))[0] == (
        "Uitbesteed: Harderij bij Bodycote, verwacht 11-01-2027 | Daarna uitbesteden: Verzinken bij Chromolux")


def test_open_per_order_met_basisnummer():
    per = open_per_order([{"productienummer": "33285996/001"}, {"productienummer": "33285996"}])
    assert len(per["33285996"]) == 2


def test_orders_tegel_toont_uitbesteed():
    rij = pd.Series({
        "planstatus": "", "leverdatum": pd.Timestamp("2027-02-01"), "totaal": 0, "gereed": 0, "aantal": 5,
        "voortgang": 0, "artikelnummer": "A1", "omschrijving": "x", "ordernummer": "1",
        "uitbesteed": ("Uitbesteed: Harderij bij Bodycote, verwacht 11-01-2027", True),
    })
    assert "Uitbesteed: Harderij bij Bodycote" in order_tegel(rij, False)


def test_harderij_volgens_artikelnummer():
    assert harderij_volgens_artikel("F12345IH") == ("Inductie harden", "Sabo Boxtel")
    assert harderij_volgens_artikel("f12345ch ") == ("Inzetharden", "Bodycote")
    assert harderij_volgens_artikel("F12345") is None
    assert harderij_volgens_artikel(None) is None


def test_nog_niet_besteld_harderij_volgt_artikelnummer_en_niet_de_inkoopregel():
    regel = [{"bewerking": "Harderij", "leverancier": "Bodycote", "verwacht": None, "besteld_ja": False}]
    assert uitbesteed_tekst(regel, artikelnummer="F1IH")[0] == "Daarna uitbesteden: Inductie harden bij Sabo Boxtel"
    assert uitbesteed_tekst(regel, artikelnummer="F1CH")[0] == "Daarna uitbesteden: Inzetharden bij Bodycote"
    assert uitbesteed_tekst(regel, artikelnummer="F1")[0] == "Daarna uitbesteden: Harderij bij Bodycote"
    # verzinken en reeds bestelde regels blijven zoals in de inkoop
    verz = [{"bewerking": "Verzinken", "leverancier": "Chromolux", "besteld_ja": False}]
    assert uitbesteed_tekst(verz, artikelnummer="F1IH")[0] == "Daarna uitbesteden: Verzinken bij Chromolux"
    besteld = [{"bewerking": "Harderij", "leverancier": "Bodycote", "verwacht": "2027-01-11", "besteld_ja": True}]
    assert "Bodycote" in uitbesteed_tekst(besteld, dt.date(2027, 1, 1), artikelnummer="F1IH")[0]


def test_bakken_op_kaart_uitbesteed():
    from utils.uitbesteding import open_per_order, uitbesteed_bakken

    def regel(nr, bewerking, leverancier, besteld="2026-12-01", ja=True):
        return {"productienummer": nr, "bewerking": bewerking, "leverancier": leverancier,
                "besteld": besteld, "verwacht": "2027-01-11", "besteld_ja": ja}

    regels = [
        regel("11111111", "Harderij", "Sabo"),
        regel("11111111", "Harderij", "Sabo"),  # zelfde order en leverancier: één bak
        regel("22222222", "Harderij", "Bodycote"),
        regel("33333333", "Verzinken", "Chromolux"),
        regel("44444444", "Verzinken", "Chromolux", ja=False),  # nog niet besteld
        regel("55555555", "Overig", "Sabo"),
        regel("66666666", "Verzinken", "Chromolux", besteld="2026-12-30"),  # datum nog niet bereikt
    ]
    orders = [{"ordernummer": "11111111/001", "artikelnummer": "F.TEST.IH", "omschrijving": "As"}]
    bakken = uitbesteed_bakken(open_per_order(regels), orders, vandaag=dt.date(2026, 12, 24))
    assert set(bakken) == {"SABO-1", "BODY-1", "ZINK-1"}
    assert len(bakken["SABO-1"]) == 1 and bakken["SABO-1"][0]["artikelnummer"] == "F.TEST.IH"
    assert bakken["BODY-1"][0]["artikelnummer"] == "PO 22222222"

    veel = [regel(f"9000000{i}", "Verzinken", "Chromolux") for i in range(8)]
    vol = uitbesteed_bakken(open_per_order(veel), [], vandaag=dt.date(2026, 12, 24))
    assert len(vol) == 6 and len(vol["ZINK-6"]) == 3
