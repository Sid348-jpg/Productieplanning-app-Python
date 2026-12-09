"""
Gereedschapscatalogus: prijslijsten van leveranciers (bijv. Guhring) inlezen en opzoeken
(zonder Streamlit, zodat het te testen is). Opslag staat in utils/gereedschap_opslag.py.
"""
import io
import re

import pandas as pd

from utils.barcode import sleutel as barcode_sleutel

# Herkenning van kolomkoppen in een prijslijst (kleine letters, zonder spaties)
HERKEN = {
    "code": ["artikelnummer", "artikelnr", "bestelnummer", "bestelnr", "bestelcode", "code", "artnr",
             "art.nr", "item", "partnumber", "sku"],
    "omschrijving": ["omschrijving", "benaming", "beschrijving", "artikelomschrijving", "description",
                     "bezeichnung", "naam"],
    "prijs": ["prijs", "nettoprijs", "bruto", "brutoprijs", "listprice", "preis", "price", "lijstprijs"],
    "ean": ["ean", "ean13", "ean-code", "eancode", "gtin", "barcode", "upc"],
}
VELDEN = ["code", "omschrijving", "prijs", "ean"]
LABELS = {"code": "Code", "omschrijving": "Omschrijving", "prijs": "Prijs", "ean": "Barcode / EAN"}


def lees_prijslijst(inhoud, bestandsnaam):
    """Excel (xlsx/xls) of CSV (; , of tab) als tabel met alles als tekst."""
    if str(bestandsnaam).lower().endswith((".xlsx", ".xlsm", ".xls")):
        df = pd.read_excel(io.BytesIO(inhoud), dtype=str)
    else:
        df = pd.read_csv(io.BytesIO(inhoud), dtype=str, sep=None, engine="python",
                         encoding="utf-8-sig")
    df.columns = [str(c).strip() for c in df.columns]
    return df.dropna(how="all")


def kolom_letter(nummer):
    """0 -> A, 7 -> H, 26 -> AA (zoals de kolomletters in Excel)."""
    letter, nummer = "", nummer + 1
    while nummer:
        nummer, rest = divmod(nummer - 1, 26)
        letter = chr(65 + rest) + letter
    return letter


def raad_kolommen(kolommen):
    """{veld: kolomnaam of None}: de kolom die het best bij code/omschrijving/prijs/ean past."""
    kaal = {c: re.sub(r"[\s_]", "", str(c)).lower() for c in kolommen}
    uit = {}
    for veld in VELDEN:
        uit[veld] = None
        for woord in HERKEN[veld]:  # volgorde = voorkeur
            gevonden = next((c for c, k in kaal.items() if k == woord and c not in uit.values()), None) \
                or next((c for c, k in kaal.items() if woord in k and c not in uit.values()), None)
            if gevonden:
                uit[veld] = gevonden
                break
    return uit


def lees_prijs(waarde):
    """'1.234,50', '12,5', '12.50', '€ 12,50' -> float, anders None."""
    tekst = re.sub(r"[^\d,.\-]", "", str(waarde if waarde is not None else ""))
    if tekst in ("", "-", "nan"):
        return None
    if "," in tekst and "." in tekst:
        if tekst.rfind(",") > tekst.rfind("."):
            tekst = tekst.replace(".", "").replace(",", ".")
        else:
            tekst = tekst.replace(",", "")
    elif "," in tekst:
        tekst = tekst.replace(",", ".")
    try:
        return float(tekst)
    except ValueError:
        return None


def _tekst(waarde):
    tekst = "" if waarde is None or str(waarde).lower() == "nan" else str(waarde).strip()
    return tekst


def bouw_rijen(df, kolommen, leverancier):
    """Catalogusregels uit de tabel. Regels zonder code vallen weg; dezelfde code twee keer
    (hoofdletters tellen niet mee): de laatste telt. Geeft (rijen, aantal_overgeslagen)."""
    rijen, overgeslagen = {}, 0
    for _, r in df.iterrows():
        code = _tekst(r.get(kolommen["code"])) if kolommen.get("code") else ""
        if not code:
            overgeslagen += 1
            continue
        ean = barcode_normaal(r.get(kolommen["ean"])) if kolommen.get("ean") else ""
        rijen[code.lower()] = {
            "leverancier": leverancier.strip(),
            "code": code,
            "omschrijving": (_tekst(r.get(kolommen["omschrijving"])) if kolommen.get("omschrijving") else "") or None,
            "prijs": lees_prijs(r.get(kolommen["prijs"])) if kolommen.get("prijs") else None,
            "ean": ean or None,
        }
    return list(rijen.values()), overgeslagen


def barcode_normaal(waarde):
    from utils.barcode import normaliseer
    return normaliseer(waarde)


def code_sleutel(code):
    return re.sub(r"\s+", "", str(code or "")).lower()


def zoek(catalogus, tekst, leverancier=None):
    """Catalogusregel bij een ingetikte code of gescande barcode (EAN), of None.
    Eerst op code (exact), dan op barcode. Bij meerdere leveranciers: eventueel filteren."""
    gezocht = code_sleutel(tekst)
    if not gezocht:
        return None
    lijst = [c for c in catalogus or [] if not leverancier or c.get("leverancier") == leverancier]
    for c in lijst:
        if code_sleutel(c.get("code")) == gezocht:
            return c
    bar = barcode_sleutel(tekst)
    if bar:
        for c in lijst:
            if c.get("ean") and barcode_sleutel(c["ean"]) == bar:
                return c
    return None


def nieuwste_prijs(tests, catalogus):
    """Tests waarvan leverancier + code in de catalogus staat krijgen de catalogusprijs
    (afgesproken: de nieuwste prijslijst telt, niet de prijs van de testdag).
    Geeft nieuwe lijst; de tests zelf blijven ongewijzigd."""
    index = {(c.get("leverancier"), code_sleutel(c.get("code"))): c for c in catalogus or []}
    uit = []
    for t in tests:
        c = index.get((t.get("leverancier"), code_sleutel(t.get("gereedschap"))))
        if c is not None and c.get("prijs") is not None:
            t = {**t, "prijs": c["prijs"]}
        uit.append(t)
    return uit
