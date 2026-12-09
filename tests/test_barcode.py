# Barcodes van gereedschapdoosjes (utils/barcode.py) en kies_uit (utils/gereedschap_keuzes.py).
import io

from utils.gereedschap_keuzes import kies_uit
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


def test_kies_uit_negeert_hoofdletters_en_spaties():
    assert kies_uit(["CNMG 120408-PM"], "cnmg120408-pm") == "CNMG 120408-PM"
    assert kies_uit(["A"], "B") is None
    assert kies_uit(["A"], "") is None
