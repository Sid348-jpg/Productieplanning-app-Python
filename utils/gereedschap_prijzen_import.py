"""
Prijslijst van de leverancier inlezen en vergelijken met de prijzen in de app
(zonder Streamlit, zodat het te testen is).
"""
import io
import re

import pandas as pd

from utils.barcode import normaliseer, sleutel

CODE_WOORDEN = ("code", "artikel", "bestel", "nummer", "item", "ean")
NAAM_WOORDEN = ("omschrijving", "naam", "benaming", "description", "titel")
PRIJS_WOORDEN = ("prijs", "price", "netto", "bruto", "tarief")
BARCODE_WOORDEN = ("barcode", "streepjes", "gtin", "scan")
GEEN = "(geen)"


def lees_bestand(inhoud, bestandsnaam):
    """Excel (eerste blad) of CSV -> DataFrame met alles als tekst."""
    if str(bestandsnaam).lower().endswith((".xlsx", ".xlsm", ".xls")):
        tabel = pd.read_excel(io.BytesIO(inhoud), dtype=str)
    else:
        tabel = pd.read_csv(io.BytesIO(inhoud), dtype=str, sep=None, engine="python",
                            encoding="utf-8-sig")
    tabel.columns = [str(k).strip() for k in tabel.columns]
    return tabel.dropna(how="all")


def _raad(kolommen, woorden):
    for woord in woorden:
        for k in kolommen:
            if woord in k.lower():
                return k
    return None


def raad_kolommen(tabel):
    """Voorstel (code, omschrijving, prijs) uit de kopjes; None als niets past."""
    kolommen = list(tabel.columns)
    return (_raad(kolommen, CODE_WOORDEN), _raad(kolommen, NAAM_WOORDEN),
            _raad(kolommen, PRIJS_WOORDEN))


def raad_barcode(tabel):
    """Kolom met het getal van de barcode, uit het kopje; None als niets past."""
    return _raad(list(tabel.columns), BARCODE_WOORDEN)


def parse_prijs(waarde):
    """'€ 1.234,56' / '12,5' / '12.50' / 12 -> float; None als het geen prijs is."""
    if waarde is None or (isinstance(waarde, float) and pd.isna(waarde)):
        return None
    tekst = re.sub(r"[^\d,.\-]", "", str(waarde))
    if not tekst or not re.search(r"\d", tekst):
        return None
    if "," in tekst and "." in tekst:
        # De laatste van de twee is het decimaalteken
        if tekst.rfind(",") > tekst.rfind("."):
            tekst = tekst.replace(".", "").replace(",", ".")
        else:
            tekst = tekst.replace(",", "")
    elif "," in tekst:
        tekst = tekst.replace(",", ".")
    try:
        prijs = float(tekst)
    except ValueError:
        return None
    return prijs if prijs >= 0 else None


def vergelijk(tabel, kol_code, kol_naam, kol_prijs, artikelen, prijzen, kol_barcode=None,
              barcodes=None):
    """
    Elke regel van het bestand naast de prijs in de app.
    Status: Nieuw (gereedschap nog niet in de lijst), Duurder, Goedkoper, Gelijk,
    Nieuwe prijs (bekend gereedschap zonder prijs) of Geen prijs (kan niet gelezen worden).
    Zonder prijskolom (kol_prijs GEEN, bijv. de gereedschapslijst van Guhring): alleen Nieuw
    of Al in de lijst.
    Met een barcodekolom (kol_barcode): "barcode" is het getal en "barcode_nieuw" is True als
    dat getal nog niet aan dit gereedschap gekoppeld is (barcodes = {barcode: code}).
    Geeft [{"code", "omschrijving", "oud", "nieuw", "verschil", "status", "barcode", "barcode_nieuw"}].
    """
    bekend = {str(a["code"]).strip().lower(): str(a["code"]) for a in artikelen}
    gekoppeld = {sleutel(b): str(c).lower() for b, c in (barcodes or {}).items()}
    gezien, uit = set(), []
    for _, r in tabel.iterrows():
        code = str(r.get(kol_code) or "").strip()
        if not code or code.lower() == "nan" or code.lower() in gezien:
            continue
        gezien.add(code.lower())
        naam = "" if kol_naam in (None, GEEN) else str(r.get(kol_naam) or "").strip()
        naam = "" if naam.lower() == "nan" else naam
        zonder_prijzen = kol_prijs in (None, GEEN)
        nieuw = None if zonder_prijzen else parse_prijs(r.get(kol_prijs))
        echte_code = bekend.get(code.lower(), code)
        oud = prijzen.get(echte_code)
        if zonder_prijzen:  # alleen een gereedschapslijst (codes en omschrijvingen)
            status = "Nieuw" if code.lower() not in bekend else "Al in de lijst"
        elif nieuw is None:
            status = "Geen prijs"
        elif code.lower() not in bekend:
            status = "Nieuw"
        elif oud is None:
            status = "Nieuwe prijs"
        elif round(nieuw, 4) == round(oud, 4):
            status = "Gelijk"
        else:
            status = "Duurder" if nieuw > oud else "Goedkoper"
        barcode = "" if kol_barcode in (None, GEEN) else normaliseer(r.get(kol_barcode))
        uit.append({
            "barcode": barcode,
            "barcode_nieuw": bool(barcode) and gekoppeld.get(sleutel(barcode)) != echte_code.lower(),
            "code": echte_code, "omschrijving": naam, "oud": oud, "nieuw": nieuw,
            "verschil": (nieuw - oud) if (nieuw is not None and oud is not None) else None,
            "status": status,
        })
    return uit
