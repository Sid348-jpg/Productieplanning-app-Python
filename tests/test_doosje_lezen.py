# Gegevens van een doosje uit een foto lezen (alleen de verwerking; geen echte aanvraag).
from utils.doosje_lezen import kies_uit, verwerk_antwoord
from utils.gereedschap_keuzes import STANDAARD_TYPES, soorten_gereedschap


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


# ---- Barcode ----
import io

from utils.barcode import lees_barcodes, normaliseer, zoek_test


def test_normaliseer_haalt_spaties_en_excel_nul_weg():
    assert normaliseer(" 4045 1234 ") == "40451234"
    assert normaliseer("4045123456789.0") == "4045123456789"
    assert normaliseer(None) == "" and normaliseer("nan") == ""


def test_zoek_test_bij_barcode_nieuwste_eerst():
    tests = [{"id": 1, "barcode": "4045123456789", "gereedschap": "A1", "aangemaakt": "2026-01-01"},
             {"id": 2, "barcode": "4045123456789", "gereedschap": "A2", "aangemaakt": "2026-02-01"},
             {"id": 3, "barcode": "777", "gereedschap": "B2", "aangemaakt": "2026-03-01"}]
    assert zoek_test("04045123456789", tests)["id"] == 2  # voorloopnul maakt niet uit
    assert zoek_test("777", tests)["gereedschap"] == "B2"
    assert zoek_test("999", tests) is None
    assert zoek_test("", tests) is None


def test_foto_met_barcode_wordt_gelezen():
    import numpy as np
    import zxingcpp
    from PIL import Image
    b = zxingcpp.write_barcode(zxingcpp.BarcodeFormat.Code128, "4045123456789", width=400, height=120)
    buf = io.BytesIO()
    Image.fromarray(np.array(b)).save(buf, "PNG")
    assert lees_barcodes(buf.getvalue()) == ["4045123456789"]
