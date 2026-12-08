"""
Prijslijst van de leverancier inlezen en vergelijken met de prijzen in de app
(zonder Streamlit, zodat het te testen is).
"""
import io
import re

import pandas as pd

from utils.barcode import normaliseer, sleutel

CODE_WOORDEN = ("artikel", "code", "bestel", "nummer", "item", "ean")
NAAM_WOORDEN = ("omschrijving", "naam", "benaming", "description", "titel")
PRIJS_WOORDEN = ("prijs", "price", "netto", "bruto", "tarief")
BARCODE_WOORDEN = ("barcode", "streepjes", "gtin", "scan")
STATUS_WOORDEN = ("status", "staat")
# Status in de export van de gereedschapskast (Guhring): bij welke prijs hoort de regel
STATUS_NIEUW = "nieuw"
STATUS_NAGESLEPEN = "nageslepen"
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


def _raad(kolommen, woorden, niet=()):
    """Eerst een kopje dat precies het woord is, daarna een kopje waar het in staat."""
    for woord in woorden:
        for k in kolommen:
            if k.strip().lower() == woord:
                return k
    for woord in woorden:
        for k in kolommen:
            if woord in k.lower() and not any(n in k.lower() for n in niet):
                return k
    return None


def raad_kolommen(tabel):
    """Voorstel (code, omschrijving, prijs) uit de kopjes; None als niets past."""
    kolommen = list(tabel.columns)
    return (_raad(kolommen, CODE_WOORDEN, niet=("barcode", "status")),
            _raad(kolommen, NAAM_WOORDEN), _raad(kolommen, PRIJS_WOORDEN))


def raad_status_kolom(tabel):
    """Kolom met Nieuw / Nageslepen (zoals 'Artikel status'); None als die er niet is."""
    return _raad(list(tabel.columns), STATUS_WOORDEN)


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


def _status_soort(waarde):
    """'Nieuw' -> nieuw, 'Nageslepen' -> nageslepen, iets anders (bijv. 'Gebruikt') -> None."""
    tekst = str(waarde or "").strip().lower()
    return tekst if tekst in (STATUS_NIEUW, STATUS_NAGESLEPEN) else None


def _vergelijk_prijs(nieuw, oud):
    if nieuw is None:
        return None
    if oud is None:
        return "Nieuwe prijs"
    if round(nieuw, 4) == round(oud, 4):
        return "Gelijk"
    return "Duurder" if nieuw > oud else "Goedkoper"


def vergelijk(tabel, kol_code, kol_naam, kol_prijs, artikelen, prijzen, kol_status=None,
              kol_barcode=None, barcodes=None):
    """
    Elke code uit het bestand naast de prijzen in de app.
    prijzen: {code: nieuwprijs, "code · nageslepen": prijs na naslijpen} (zie prijzen_van).
    Een prijs van 0 telt als geen prijs. Een code die vaker voorkomt, telt één keer (de
    eerste regel met een prijs).
    Met een statuskolom (export van de gereedschapskast): regels met status Nieuw geven de
    nieuwprijs, Nageslepen de prijs na naslijpen; andere statussen (bijv. Gebruikt) geen prijs.
    Status: Nieuw (gereedschap nog niet in de lijst), Duurder, Goedkoper, Gelijk,
    Nieuwe prijs (bekend gereedschap zonder prijs) of Geen prijs (geen prijs in het bestand).
    Verandert alleen de naslijpprijs, dan is de status "Nageslepen prijs".
    Zonder prijskolom (kol_prijs GEEN, bijv. de gereedschapslijst van Guhring): alleen Nieuw
    of Al in de lijst.
    Met een barcodekolom (kol_barcode): "barcode" is het getal (de eerste regel met een
    barcode) en "barcode_nieuw" is True als dat getal nog niet aan dit gereedschap gekoppeld
    is (barcodes = {barcode: code}).
    Geeft [{"code", "omschrijving", "oud", "nieuw", "verschil", "oud_nageslepen",
    "nieuw_nageslepen", "status", "barcode", "barcode_nieuw"}].
    """
    from utils.gereedschap_kosten import prijs_sleutel

    bekend = {str(a["code"]).strip().lower(): str(a["code"]) for a in artikelen}
    gekoppeld = {sleutel(b): str(c).lower() for b, c in (barcodes or {}).items()}
    zonder_prijzen = kol_prijs in (None, GEEN)
    met_status = kol_status not in (None, GEEN)
    met_barcode = kol_barcode not in (None, GEEN)
    per_code, volgorde = {}, []
    for _, r in tabel.iterrows():
        code = str(r.get(kol_code) or "").strip()
        if not code or code.lower() == "nan":
            continue
        if code.lower() not in per_code:
            naam = "" if kol_naam in (None, GEEN) else str(r.get(kol_naam) or "").strip()
            naam = "" if naam.lower() == "nan" else " ".join(naam.split())
            per_code[code.lower()] = {"code": code, "omschrijving": naam, "nieuw": None,
                                      "nieuw_nageslepen": None, "barcode": ""}
            volgorde.append(code.lower())
        if met_barcode and not per_code[code.lower()]["barcode"]:
            per_code[code.lower()]["barcode"] = normaliseer(r.get(kol_barcode))
        if zonder_prijzen:
            continue
        prijs = parse_prijs(r.get(kol_prijs))
        if prijs is None or prijs <= 0:
            continue
        soort = _status_soort(r.get(kol_status)) if met_status else STATUS_NIEUW
        veld = {STATUS_NIEUW: "nieuw", STATUS_NAGESLEPEN: "nieuw_nageslepen"}.get(soort)
        regel = per_code[code.lower()]
        if veld and regel[veld] is None:
            regel[veld] = prijs

    uit = []
    for k in volgorde:
        regel = per_code[k]
        code = bekend.get(k, regel["code"])
        oud = prijzen.get(prijs_sleutel(code))
        oud_n = prijzen.get(prijs_sleutel(code, True))
        nieuw, nieuw_n = regel["nieuw"], regel["nieuw_nageslepen"]
        if zonder_prijzen:
            status = "Nieuw" if k not in bekend else "Al in de lijst"
        elif k not in bekend:
            status = "Nieuw"
        else:
            status = _vergelijk_prijs(nieuw, oud)
            status_n = _vergelijk_prijs(nieuw_n, oud_n)
            if status in (None, "Gelijk") and status_n not in (None, "Gelijk"):
                status = "Nageslepen prijs"
            elif status is None:
                status = "Gelijk" if status_n == "Gelijk" else "Geen prijs"
        barcode = regel["barcode"]
        uit.append({
            "barcode": barcode,
            "barcode_nieuw": bool(barcode) and gekoppeld.get(sleutel(barcode)) != code.lower(),
            "code": code, "omschrijving": regel["omschrijving"], "oud": oud, "nieuw": nieuw,
            "verschil": (nieuw - oud) if (nieuw is not None and oud is not None) else None,
            "oud_nageslepen": oud_n, "nieuw_nageslepen": nieuw_n, "status": status,
        })
    return uit
