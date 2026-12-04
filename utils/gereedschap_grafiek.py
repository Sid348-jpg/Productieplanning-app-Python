"""
Gegevens voor de grafiek van Gereedschap testen: tests naast hun benchmark.

Los van Streamlit, zodat het met gewone tests te controleren is.
"""

from utils import gereedschap_berekening as bk
from utils import gereedschap_opslag as op

# (naam in de grafiek, naam in bk.SCORE_KOLOMMEN, rekenfunctie, eenheid, decimalen)
METINGEN = [
    ("Standtijd (stuks per snijkant)", "Standtijd", bk.stuks_per_snijkant, "stuks", 0),
    ("Kosten per stuk (€)", "Kosten/stuk", bk.kosten_per_stuk, "€", 3),
    ("Bewerkingstijd (sec)", "Tijd", bk.bewerkingstijd_sec, "sec", 1),
]

BENCHMARK, BETER, SLECHTER, GELIJK = "Benchmark", "Beter", "Slechter", "Gelijk"


def getekst(waarde, eenheid, decimalen):
    tekst = f"{waarde:,.{decimalen}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"€ {tekst}" if eenheid == "€" else f"{tekst} {eenheid}"


def _naam(test, gebruikt):
    """Korte naam voor een balk: leverancier + datum; uniek gemaakt met het id."""
    datum = str(test.get("datum") or "")[:10]
    dag = "-".join(reversed(datum.split("-")[1:])) if datum.count("-") == 2 else ""
    naam = test.get("leverancier") or "-"
    if dag:
        naam = f"{naam} ({dag})"
    if naam in gebruikt:
        naam = f"{naam} #{test.get('id')}"
    gebruikt.add(naam)
    return naam


def vergeleken_tests(tests, benchmark):
    """Alle tests die met deze benchmark vergeleken worden."""
    return [t for t in tests if str(t.get("benchmark_id")) == str(benchmark.get("id"))
            and str(t.get("id")) != str(benchmark.get("id"))]


def grafiek_regels(tests, benchmark):
    """Eén regel per test per meting; de benchmark staat bovenaan.
    Tests zonder waarde voor een meting worden bij die meting overgeslagen."""
    gebruikt = set()
    rij = [(benchmark, _naam(benchmark, gebruikt))]
    rij += [(t, _naam(t, gebruikt)) for t in vergeleken_tests(tests, benchmark)]
    regels = []
    for meting, score_naam, functie, eenheid, dec in METINGEN:
        bm_waarde = functie(benchmark)
        for volgorde, (t, naam) in enumerate(rij):
            waarde = functie(t)
            if waarde is None:
                continue
            tekst = getekst(waarde, eenheid, dec)
            # Kort label bij de balk (past op een telefoon); de waarde staat in de tooltip
            if t is benchmark:
                status, pct, label = BENCHMARK, None, "benchmark"
            else:
                pct = bk.verschil_procent(waarde, bm_waarde)
                beter = bk.is_beter(score_naam, pct)
                status = GELIJK if beter is None else (BETER if beter else SLECHTER)
                if pct is None:
                    label = ""
                else:
                    woord = {BETER: " beter", SLECHTER: " slechter", GELIJK: ""}[status]
                    label = f"{round(pct):+d}%{woord}"
            regels.append({
                "meting": meting, "naam": naam, "volgorde": volgorde,
                "waarde": waarde, "tekst": tekst, "procent": pct,
                "status": status, "label": label,
                "gereedschap": op.benchmark_label(t),
            })
    return regels
