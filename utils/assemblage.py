# Assemblageplanning: de Bemet-export "Calc WerkVB" (PDF) lezen en per week indelen.
# Zonder Streamlit, zodat het te testen is.
import datetime as dt
import io

NAAM = "assemblage"  # naam in de Supabase-tabel 'gegevens'
STATUS_IN_PRODUCTIE = "7"  # Bemet: "In productie gegeven"

# Waar elke kolom in de PDF begint (in punten vanaf links)
KOLOMMEN = [
    (24.0, "status"), (60.7, "calculatienummer"), (138.8, "artikelnummer"),
    (233.3, "omschrijving"), (373.7, "geproduceerd"), (426.8, "productie_gereed"),
    (504.0, "leveraantal"), (570.0, "werkelijke_leverdatum"), (636.0, "klant"),
    (751.5, "project"), (815.3, "productienummer"), (896.3, "leverdatum"),
    (952.5, "aantal"), (1011.0, "rest"),
]


def regels_uit_tekens(tekens):
    """
    Tekens van één bladzijde (dicts met text, x0, x1, top, in de volgorde van de PDF)
    -> regels als {kolomnaam: tekst}. Elke cel is in de PDF los geschreven; te lange
    tekst loopt door de volgende kolom heen en blijft zo bij de eigen cel.
    """
    cellen = []  # [top, x0, tekst]
    vorige = None
    for t in tekens:
        nieuw = (
            vorige is None
            or abs(t["top"] - vorige["top"]) > 1
            or abs(t["x0"] - vorige["x1"]) > 1.5
            or any(abs(t["x0"] - x) < 0.3 for x, _ in KOLOMMEN)
        )
        if nieuw:
            cellen.append([t["top"], t["x0"], t["text"]])
        else:
            cellen[-1][2] += t["text"]
        vorige = t
    regels = {}
    for top, x0, tekst in cellen:
        kolom = next((naam for x, naam in reversed(KOLOMMEN) if x0 >= x - 1), None)
        if kolom and tekst.strip():
            regel = regels.setdefault(round(top), {})
            regel[kolom] = f"{regel.get(kolom, '')} {tekst.strip()}".strip()
    return [regels[top] for top in sorted(regels)]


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


def orders_uit_regels(regels):
    """Alleen de regels met status 7 (nog te assembleren), op leverdatum."""
    orders = []
    for r in regels:
        if r.get("status") != STATUS_IN_PRODUCTIE or not r.get("artikelnummer"):
            continue
        orders.append({
            "artikelnummer": r["artikelnummer"],
            "omschrijving": r.get("omschrijving", ""),
            "klant": r.get("klant", ""),
            "project": r.get("project", ""),
            "productienummer": r.get("productienummer", ""),
            "leverdatum": _datum(r.get("leverdatum")),
            "aantal": _getal(r.get("aantal")),
            "geproduceerd": _getal(r.get("geproduceerd")),
        })
    return sorted(orders, key=lambda o: (o["leverdatum"] or "9999", o["artikelnummer"]))


def lees_calculatie_pdf(inhoud):
    """De PDF-export uit Bemet (bytes) -> lijst met open assemblageorders."""
    import pdfplumber  # pas hier: alleen nodig bij het importeren

    regels = []
    with pdfplumber.open(io.BytesIO(inhoud)) as pdf:
        if not pdf.pages or "Calculatienummer" not in (pdf.pages[0].extract_text() or ""):
            raise ValueError("Dit is niet de Bemet-export met de calculaties (Calc WerkVB).")
        for bladzijde in pdf.pages:
            regels += regels_uit_tekens(bladzijde.chars)
    orders = orders_uit_regels(regels)
    if not orders:
        raise ValueError("Geen orders met status 7 (in productie gegeven) gevonden.")
    return orders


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
