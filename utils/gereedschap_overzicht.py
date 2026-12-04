"""
Overzicht van de pagina Gereedschap testen: filters en tabelregels.

Los van Streamlit, zodat het met gewone tests te controleren is.
"""

from utils import gereedschap_berekening as bk
from utils import gereedschap_opslag as op

# Filters: (veld in de test, label in de app)
FILTERS = [
    ("bewerking", "Bewerking"),
    ("soort_bewerking", "Soort bewerking"),
    ("artikelnummer", "Artikelnummer"),
    ("leverancier", "Leverancier"),
    ("gereedschap_type", "Type gereedschap"),
    ("operator", "Operator"),
]

# Scorekolommen in de tabel: kolomnaam in bk.SCORE_KOLOMMEN -> veldnaam
SCORE_VELDEN = {
    "Standtijd": "score_standtijd",
    "Kosten/stuk": "score_kosten",
    "Tijd": "score_tijd",
    "Q": "score_q",
}


def filter_opties(tests, veld):
    """Alle waarden die bij dit veld voorkomen (voor de keuzelijst)."""
    return op.unieke_waarden(tests, veld)


def filter_tests(tests, gekozen):
    """Alleen de tests die bij alle gekozen filters passen.

    gekozen: {veld: [waarden]}; een lege lijst betekent "alles".
    """
    def past(t):
        for veld, waarden in gekozen.items():
            if waarden and str(t.get(veld) or "").strip() not in waarden:
                return False
        return True

    return [t for t in tests if past(t)]


def tabel_regels(tests, alle_tests):
    """Eén regel per test voor de tabel. alle_tests is nodig om de benchmark
    te vinden, ook als die zelf weggefilterd is."""
    regels = []
    for t in tests:
        bm = op.benchmark_van(alle_tests, t)
        regel = {
            "id": t.get("id"),
            "leverancier": t.get("leverancier") or "",
            "benchmark": "✓" if t.get("is_benchmark") else "",
        }
        for naam, pct in bk.score(t, bm).items():
            regel[SCORE_VELDEN[naam]] = pct
        regel.update({
            "gereedschap": t.get("gereedschap") or t.get("gereedschap_type") or "",
            "bewerking": t.get("bewerking") or "",
            "soort": t.get("soort_bewerking") or "",
            "artikelnummer": t.get("artikelnummer") or "",
            "datum": t.get("datum") or "",
            "gereedschap_type": t.get("gereedschap_type") or "",
            "operator": t.get("operator") or "",
            "materiaal": t.get("materiaal") or "",
            "machine": t.get("bewerkingsplaats") or "",
            "vergeleken_met": op.benchmark_label(bm) if bm else "",
            "stuks_per_snijkant": bk.stuks_per_snijkant(t),
            "tijd_sec": bk.bewerkingstijd_sec(t),
            "q": bk.spaanvolume_q(t),
            "kosten_per_stuk": bk.kosten_per_stuk(t),
            "seriegrootte": bk.getal(t.get("seriegrootte")),
            "kosten_per_serie": bk.kosten_per_serie(t),
        })
        regels.append(regel)
    return regels


def dashboard_cijfers(tests, vandaag):
    """Cijfers voor de tegel op het dashboard: (tests deze maand, totaal,
    regel over de beste test). De beste test = grootste daling in kosten per
    stuk t.o.v. zijn eigen benchmark (afgerond minstens 1% goedkoper)."""
    maand = vandaag.strftime("%Y-%m")
    deze_maand = sum(1 for t in tests if str(t.get("datum") or "")[:7] == maand)
    beste, beste_pct = None, None
    for t in tests:
        bm = op.benchmark_van(tests, t)
        pct = bk.score(t, bm)["Kosten/stuk"] if bm else None
        if pct is not None and round(pct) < 0 and (beste_pct is None or pct < beste_pct):
            beste, beste_pct = t, pct
    if beste is None:
        regel = "Nog geen test goedkoper dan de benchmark"
    else:
        regel = f"Beste: {beste.get('leverancier') or '-'} {round(beste_pct)}% kosten/stuk"
    return deze_maand, len(tests), regel
