# Gegevens van een doosje uit een foto lezen (alleen de verwerking; geen echte aanvraag).
from utils.doosje_lezen import kies_uit, verwerk_antwoord
from utils.gereedschap_keuzes import STANDAARD_TYPES, soorten_gereedschap
from utils.gereedschap_kosten import kosten_per


def test_antwoord_in_codeblok_wordt_gelezen():
    uit = verwerk_antwoord('```json\n{"code": "CNMG 120408-PM", "leverancier": "Merk X", '
                           '"soort": "Wisselplaat", "is_wisselplaat": true, '
                           '"snijkanten_per_plaat": "2", "afmeting": null}\n```')
    assert uit["code"] == "CNMG 120408-PM"
    assert uit["leverancier"] == "Merk X"
    assert uit["is_wisselplaat"] is True
    assert uit["snijkanten_per_plaat"] == 2
    assert uit["afmeting"] == ""


def test_onleesbaar_antwoord_geeft_lege_velden():
    uit = verwerk_antwoord("Sorry, dat kan ik niet lezen")
    assert uit["code"] == "" and uit["is_wisselplaat"] is False
    assert uit["snijkanten_per_plaat"] is None


def test_kies_uit_negeert_hoofdletters_en_spaties():
    assert kies_uit(["CNMG 120408-PM"], "cnmg120408-pm") == "CNMG 120408-PM"
    assert kies_uit(["A"], "B") is None
    assert kies_uit(["A"], "") is None


def test_soorten_gereedschap_standaard_eerst_dan_eigen():
    assert soorten_gereedschap(["Tap", "Zaag", None, " "], ["Zaag"]) == STANDAARD_TYPES + ["Zaag"]


def test_kosten_per_soort_gereedschap():
    boekingen = [{"ordernummer": "1", "code": "A", "aantal": 2},
                 {"ordernummer": "1", "code": "B", "aantal": 1}]
    uit = kosten_per(boekingen, {"A": 10.0, "B": 5.0}, "Soort gereedschap", {"A": "Tap"})
    assert uit["Tap"]["kosten"] == 20.0
    assert uit["Onbekend"]["kosten"] == 5.0
