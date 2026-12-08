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


# ---- Barcode ----
import io

from utils.barcode import lees_barcodes, normaliseer, zoek_gereedschap
from utils.gereedschap_prijzen_import import raad_barcode, vergelijk
import pandas as pd


def test_normaliseer_haalt_spaties_en_excel_nul_weg():
    assert normaliseer(" 4045 1234 ") == "40451234"
    assert normaliseer("4045123456789.0") == "4045123456789"
    assert normaliseer(None) == "" and normaliseer("nan") == ""


def test_zoek_gereedschap_via_koppeling_of_eigen_code():
    koppelingen = {"4045123456789": "A1"}
    assert zoek_gereedschap("4045123456789", koppelingen, ["B2"]) == "A1"
    assert zoek_gereedschap("04045123456789", koppelingen, ["B2"]) == "A1"  # voorloopnul
    assert zoek_gereedschap("777", koppelingen, ["777", "B2"]) == "777"
    assert zoek_gereedschap("999", koppelingen, ["B2"]) is None
    assert zoek_gereedschap("", koppelingen, ["B2"]) is None


def test_foto_met_barcode_wordt_gelezen():
    import numpy as np
    import zxingcpp
    from PIL import Image
    b = zxingcpp.write_barcode(zxingcpp.BarcodeFormat.Code128, "4045123456789", width=400, height=120)
    buf = io.BytesIO()
    Image.fromarray(np.array(b)).save(buf, "PNG")
    assert lees_barcodes(buf.getvalue()) == ["4045123456789"]


def test_import_koppelt_barcode_aan_gereedschap():
    tabel = pd.DataFrame({"Code": ["A1", "B2"], "Streepjescode": ["111.0", "222"]})
    assert raad_barcode(tabel) == "Streepjescode"
    uit = vergelijk(tabel, "Code", None, None, [{"code": "A1"}], {},
                    kol_barcode="Streepjescode", barcodes={"111": "A1"})
    per_code = {r["code"]: r for r in uit}
    assert per_code["A1"]["barcode"] == "111" and per_code["A1"]["barcode_nieuw"] is False
    assert per_code["B2"]["barcode_nieuw"] is True and per_code["B2"]["status"] == "Nieuw"
