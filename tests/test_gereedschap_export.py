# Tests voor de export van Gereedschap testen (utils/gereedschap_export.py).
import io

from PIL import Image as PilImage

from utils import gereedschap_export as ex

BM = {"id": 1, "bewerking": "Draaien", "leverancier": "Sandvik", "datum": "2026-11-30",
      "vc": 220, "voeding_f": 0.25, "snedediepte_ap": 2, "diameter": 60, "snijlengte": 100,
      "standtijd": 120, "prijs": 12, "aantal_snijkanten": 4, "is_benchmark": True,
      "gereedschap": "CNMG 120408-PM"}
PROEF = dict(BM, id=2, leverancier="Iscar", datum="2026-12-01", vc=250, standtijd=150,
             prijs=15, is_benchmark=False, benchmark_id=1, seriegrootte=500,
             parameters={"Koelmiddeldruk": "40"}, opmerkingen="Mooie spaan",
             fotos=["fotos/a.png", "fotos/kapot.png"], gereedschap="CNMG 120408-MF")


def _png(kleur="red"):
    buffer = io.BytesIO()
    PilImage.new("RGB", (300, 120), kleur).save(buffer, "PNG")
    return buffer.getvalue()


def test_excel_tabel():
    df = ex.excel_tabel([PROEF, BM], [PROEF, BM])
    iscar = df.iloc[0]
    assert iscar["Leverancier"] == "Iscar"
    assert iscar["Standtijd %"] == 25 and iscar["Kosten/stuk %"] == 0
    assert iscar["Vergeleken met"].startswith("Sandvik")
    assert iscar["Extra parameters"] == "Koelmiddeldruk: 40"
    assert df.iloc[1]["Benchmark"] == "ja"


def test_excel_bestand_is_te_openen():
    import openpyxl
    blad = openpyxl.load_workbook(io.BytesIO(ex.excel_bestand([PROEF, BM], [PROEF, BM]))).active
    assert blad["A1"].value == "Leverancier"
    assert blad["A2"].value == "Iscar"
    assert blad.max_row == 3


def test_pdf_rapport_met_logo_en_fotos():
    opgehaald = []

    def haal(pad):
        opgehaald.append(pad)
        if pad == "fotos/kapot.png":
            raise RuntimeError("niet gevonden")   # een kapotte foto stopt het rapport niet
        return _png("blue" if pad.startswith("logos/") else "red")

    pdf = ex.pdf_rapport(PROEF, [PROEF, BM], haal, "logos/iscar.png")
    assert pdf.startswith(b"%PDF")
    assert opgehaald == ["logos/iscar.png", "fotos/a.png", "fotos/kapot.png"]
    assert pdf.count(b"/Subtype /Image") == 2      # logo + 1 foto


def test_pdf_zonder_bestanden_en_benchmark():
    pdf = ex.pdf_rapport({"id": 3, "bewerking": "Vertanden", "leverancier": "Gühring"}, [])
    assert pdf.startswith(b"%PDF")


def test_bestandsnaam():
    assert ex.bestandsnaam(PROEF, "pdf") == "gereedschapstest_Iscar_2026-12-01.pdf"
    assert ex.bestandsnaam({"leverancier": "Paul Horn"}, "pdf") == "gereedschapstest_Paul_Horn.pdf"


def test_mail_tekst_en_link():
    onderwerp, tekst = ex.mail_tekst(dict(PROEF, verkoper="Charles"), [PROEF, BM],
                                     "jan.de.vries@voorbeeld.nl")
    assert onderwerp.startswith("Resultaat gereedschapstest Iscar")
    assert tekst.startswith("Beste Charles,")
    assert "- Standtijd: +25% (beter)" in tekst
    assert "- Kosten/stuk: gelijk" in tekst
    assert tekst.rstrip().endswith("Jan De Vries")
    link = ex.mailto_link(" inkoop@iscar.nl ", onderwerp, tekst)
    assert link.startswith("mailto:inkoop@iscar.nl?subject=Resultaat%20gereedschapstest")
    assert "%0A" in link and "\n" not in link
    assert ex.is_email("a.b@iscar.nl") and not ex.is_email("iscar") and not ex.is_email("a@b")
    # Zonder benchmark en zonder verkoper
    _, tekst = ex.mail_tekst(BM, [BM])
    assert tekst.startswith("Beste,") and "Resultaat ten opzichte" not in tekst


def test_pdf_altijd_een_pagina_en_kleine_fotos():
    import re

    def groot(kleur):
        buffer = io.BytesIO()
        PilImage.new("RGB", (4000, 3000), kleur).save(buffer, "JPEG")
        return buffer.getvalue()

    fotos = {f"fotos/{i}.jpg": groot(k) for i, k in enumerate(["red", "green", "blue", "gray", "black"])}
    vol = dict(PROEF, fotos=list(fotos), opmerkingen="Lange opmerking over de slijtage. " * 300,
               parameters={f"Parameter {i}": "waarde" for i in range(12)})
    pdf = ex.pdf_rapport(vol, [vol, BM], lambda pad: fotos.get(pad) or _png("blue"), "logos/x.png")
    assert len(re.findall(rb"/Type /Page[^s]", pdf)) == 1
    assert pdf.count(b"/Subtype /Image") == 5          # logo + max. 4 foto's
    assert len(pdf) < 1_500_000                        # foto's verkleind om te mailen


def test_spiebaan_regels_en_pdf():
    t = {"id": 5, "bewerking": "Draaien", "soort_bewerking": "Spiebaansteken",
         "leverancier": "Paul Horn", "snedediepte_ap": 4, "toerental": 500, "voeding_f": 0.04}
    assert ex.spiebaan_regels(t) == ["Slaglengte: 32 mm (vast)", "Slagen per minuut: 1.000",
                                     "Aantal slagen: 200", "Snedediepte per slag: 0,02 mm"]
    assert ex.spiebaan_regels(BM) == []
    assert ex.pdf_rapport(t, [t]).startswith(b"%PDF")
    vertand = {"id": 6, "bewerking": "Vertanden", "soort_bewerking": "Afwikkelen",
               "vertand_product": "Wormwiel", "snijlengte": 12, "leverancier": "Gühring"}
    assert ex.pdf_rapport(vertand, [vertand]).startswith(b"%PDF")
