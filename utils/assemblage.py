# Assemblageplanning: de Bemet-export "Calc WerkVB" (CSV) lezen en per week indelen.
# Zonder Streamlit, zodat het te testen is.
import csv
import datetime as dt
import io

NAAM = "assemblage"  # naam in de Supabase-tabel 'gegevens'
STATUS_IN_PRODUCTIE = "7"  # Bemet: "In productie gegeven"

# Kolomnamen in de export die nodig zijn
KOLOMMEN = [
    "Status", "Artikelnummer", "Omschrijving", "Geproduceerd", "Klantnaam",
    "Projectnummer", "Productienummer", "Leverdatum", "Seriegrootte",
]


def _getal(tekst):
    try:
        return int(str(tekst).strip())
    except ValueError:
        return 0


def _datum(tekst):
    """'19-06-2026' -> '2026-06-19', anders ''."""
    try:
        return dt.datetime.strptime(str(tekst).strip(), "%d-%m-%Y").date().isoformat()
    except ValueError:
        return ""


def lees_calculatie_csv(tekst):
    """
    De CSV-export uit Bemet (tekst, puntkomma's) -> lijst met de orders met status 7
    (nog te assembleren), op leverdatum.
    """
    lezer = csv.DictReader(io.StringIO(tekst.lstrip("\ufeff")), delimiter=";")
    ontbreekt = [k for k in KOLOMMEN if k not in (lezer.fieldnames or [])]
    if ontbreekt:
        raise ValueError(
            "Dit is niet de Bemet-export met de calculaties (Calc WerkVB). "
            f"Kolommen die ontbreken: {', '.join(ontbreekt)}."
        )
    orders = []
    for r in lezer:
        r = {k: (v or "").strip() for k, v in r.items() if k}
        if r["Status"] != STATUS_IN_PRODUCTIE or not r["Artikelnummer"]:
            continue
        orders.append({
            "artikelnummer": r["Artikelnummer"],
            "omschrijving": r["Omschrijving"],
            "klant": r["Klantnaam"],
            "project": r["Projectnummer"],
            "productienummer": r["Productienummer"],
            "leverdatum": _datum(r["Leverdatum"]),
            "aantal": _getal(r["Seriegrootte"]),
            "geproduceerd": _getal(r["Geproduceerd"]),
        })
    if not orders:
        raise ValueError("Geen orders met status 7 (in productie gegeven) gevonden.")
    return sorted(orders, key=lambda o: (o["leverdatum"] or "9999", o["artikelnummer"]))


def productgroep(artikelnummer):
    """'P.THG30.01' -> 'THG30'."""
    delen = str(artikelnummer or "").split(".")
    return delen[1] if len(delen) > 1 else delen[0]


def per_week(orders, vandaag):
    """
    [(titel, te_laat, orders)]: eerst alles met een leverdatum vóór vandaag,
    daarna per weeknummer, orders zonder leverdatum achteraan.
    """
    te_laat, weken, zonder = [], {}, []
    for o in sorted(orders, key=lambda o: o["leverdatum"] or "9999"):
        if not o["leverdatum"]:
            zonder.append(o)
            continue
        datum = dt.date.fromisoformat(o["leverdatum"])
        if datum < vandaag:
            te_laat.append(o)
        else:
            jaar, week, _ = datum.isocalendar()
            weken.setdefault((jaar, week), []).append(o)
    groepen = [("Te laat", True, te_laat)] if te_laat else []
    groepen += [(f"Week {week} ({jaar})", False, lijst) for (jaar, week), lijst in sorted(weken.items())]
    if zonder:
        groepen.append(("Zonder leverdatum", False, zonder))
    return groepen
