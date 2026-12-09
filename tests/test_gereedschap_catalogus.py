# Tests voor de gereedschapscatalogus en het instelblad (nep-gegevens, nooit echte prijzen).
import pandas as pd

from utils import gereedschap_catalogus as cat
from utils import gereedschap_instelblad as ib

LIJST = pd.DataFrame({"Artikelnr": ["A-1", "A-2", "", "a-1"], "Benaming": ["Boor", "Frees", "x", "Boor 2"],
                      "Nettoprijs": ["1.234,50", "12,5", "1", "9,99"], "EAN-code": ["4012345678905.0", "", "", ""]})


def test_kolommen_herkend():
    gok = cat.raad_kolommen(list(LIJST.columns))
    assert gok == {"code": "Artikelnr", "omschrijving": "Benaming", "prijs": "Nettoprijs",
                   "ean": "EAN-code", "merk": None}


def test_prijs_lezen():
    assert cat.lees_prijs("1.234,50") == 1234.5
    assert cat.lees_prijs("€ 12,5") == 12.5
    assert cat.lees_prijs("12.50") == 12.5
    assert cat.lees_prijs("") is None


def test_rijen_en_dubbele_code():
    kol = {**cat.raad_kolommen(list(LIJST.columns)), "merk": None}
    rijen, weg = cat.bouw_rijen(LIJST, kol, "Voorbeeld")
    assert weg == 1 and len(rijen) == 2  # a-1 telt als dubbel van A-1: de laatste telt
    assert {r["code"] for r in rijen} == {"a-1", "A-2"}
    assert rijen[0]["prijs"] == 9.99


def test_csv_lezen():
    df = cat.lees_prijslijst("Code;Prijs\nX1;1,5\n".encode(), "lijst.csv")
    assert list(df.columns) == ["Code", "Prijs"] and df.iloc[0]["Prijs"] == "1,5"


CAT = [{"leverancier": "Voorbeeld", "code": "AB 12", "omschrijving": "Boor", "prijs": 20.0,
        "ean": "0004012345678905"}]


def test_zoeken_op_code_en_barcode():
    assert cat.zoek(CAT, "ab12")["code"] == "AB 12"
    assert cat.zoek(CAT, "4012345678905")["code"] == "AB 12"  # voorloopnullen tellen niet
    assert cat.zoek(CAT, "nietbestaand") is None


def test_nieuwste_prijs_overschrijft_testprijs():
    tests = [{"leverancier": "Voorbeeld", "gereedschap": "ab 12", "prijs": 5},
             {"leverancier": "Ander", "gereedschap": "ab 12", "prijs": 5}]
    uit = cat.nieuwste_prijs(tests, CAT)
    assert uit[0]["prijs"] == 20.0 and uit[1]["prijs"] == 5 and tests[0]["prijs"] == 5


BM = {"id": 1, "bewerking": "Draaien", "soort_bewerking": "Voordraaien", "artikelnummer": "F.1",
      "leverancier": "Voorbeeld", "gereedschap": "AB 12", "vc": 200, "voeding_f": 0.2,
      "standtijd": 100, "cyclustijd_sec": 30, "seriegrootte": 50, "machine": "x",
      "bewerkingsplaats": "DR1", "opmerkingen": "n", "fotos": ["a"], "is_benchmark": True, "prijs": 7}


def test_kopie_neemt_alleen_gereedschap_en_snijgegevens_mee():
    nieuw = ib.kopie_voor_artikel(BM, "F.2")
    assert nieuw["artikelnummer"] == "F.2" and nieuw["is_benchmark"] and nieuw["vc"] == 200
    assert nieuw["gereedschap"] == "AB 12" and nieuw["prijs"] == 7
    for weg in ("standtijd", "cyclustijd_sec", "seriegrootte", "bewerkingsplaats", "opmerkingen", "fotos", "id"):
        assert weg not in nieuw


def test_bestaande_benchmark_van_doelartikel():
    ander = dict(BM, id=2, artikelnummer="f.2")
    assert ib.bestaande_benchmark([BM, ander], BM, "F.2")["id"] == 2
    assert ib.bestaande_benchmark([BM], BM, "F.2") is None


def test_instelblad_pdf():
    pdf = ib.pdf_instelblad("F.1", "As", ib.benchmarks_van([BM], "f.1"))
    assert pdf.startswith(b"%PDF")


def test_kolom_letter():
    assert [cat.kolom_letter(i) for i in (0, 7, 25, 26, 27)] == ["A", "H", "Z", "AA", "AB"]


def test_merk_kolom_splitst_leveranciers():
    df = pd.DataFrame({"Bestelnr": ["1", "2", "3", "1"], "Fabrikant": ["GUHRING", "Merk B", "", "Merk B"]})
    kol = cat.raad_kolommen(list(df.columns))
    assert kol["merk"] == "Fabrikant"
    rijen, weg = cat.bouw_rijen(df, kol, "Voorbeeld", ["Gühring"])
    assert weg == 0
    assert cat.per_leverancier(rijen) == {"Merk B": 2, "Gühring": 1, "Voorbeeld": 1}
    # zelfde code bij een ander merk is een ander artikel
    assert {(r["leverancier"], r["code"]) for r in rijen} == {
        ("Gühring", "1"), ("Merk B", "2"), ("Voorbeeld", "3"), ("Merk B", "1")}


def test_codes_die_barcodes_zijn():
    assert cat.lijkt_barcode([{"code": "4031093684835"}, {"code": "5 00394 504424"}, {"code": "X1"}])
    assert not cat.lijkt_barcode([{"code": "06737271"}, {"code": "X1"}])
